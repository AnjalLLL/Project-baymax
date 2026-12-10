"""Booking rules. All seat state changes go through here, never through views directly."""

from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone

from apps.events.models import Seat

from .models import Booking


class SeatUnavailable(Exception):
    pass


class IdempotencyConflict(Exception):
    pass


def _is_held(seat, now):
    return seat.status == Seat.Status.HELD and seat.hold_expires_at > now


def hold_seat(seat_id, user):
    """Hold a seat for SEAT_HOLD_MINUTES. Exactly one of many concurrent callers wins."""
    try:
        with transaction.atomic():
            # nowait: losers fail at once with "seat taken" instead of queueing on the lock.
            seat = Seat.objects.select_for_update(nowait=True).get(id=seat_id)
            now = timezone.now()
            if seat.status == Seat.Status.BOOKED:
                raise SeatUnavailable
            if _is_held(seat, now) and seat.held_by_id != user.id:
                raise SeatUnavailable
            seat.status = Seat.Status.HELD
            seat.held_by = user
            seat.hold_expires_at = now + timedelta(minutes=settings.SEAT_HOLD_MINUTES)
            seat.save(update_fields=["status", "held_by", "hold_expires_at"])
            return seat
    except OperationalError as e:  # row locked by another request
        raise SeatUnavailable from e


def confirm_booking(seat_id, user, idempotency_key):
    """Turn the user's own live hold into a booking. Safe to retry with the same key."""
    existing = Booking.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.user_id != user.id:
            raise IdempotencyConflict
        return existing

    try:
        with transaction.atomic():
            seat = Seat.objects.select_for_update().get(id=seat_id)
            # A parallel retry may have booked while we waited for the lock.
            existing = Booking.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                if existing.user_id != user.id:
                    raise IdempotencyConflict
                return existing
            if not (_is_held(seat, timezone.now()) and seat.held_by_id == user.id):
                raise SeatUnavailable
            booking = Booking.objects.create(seat=seat, user=user, idempotency_key=idempotency_key)
            seat.status = Seat.Status.BOOKED
            seat.hold_expires_at = None
            seat.save(update_fields=["status", "hold_expires_at"])
            return booking
    except IntegrityError as e:
        # Two retries with the same key raced past the first check.
        existing = Booking.objects.filter(idempotency_key=idempotency_key).first()
        if existing and existing.user_id == user.id:
            return existing
        raise SeatUnavailable from e


def release_expired_holds():
    """Free seats whose hold ran out. Returns how many were released."""
    return Seat.objects.filter(status=Seat.Status.HELD, hold_expires_at__lte=timezone.now()).update(
        status=Seat.Status.FREE, held_by=None, hold_expires_at=None
    )
