from datetime import timedelta

import pytest
from django.utils import timezone

from apps.bookings import services
from apps.bookings.models import Booking
from apps.events.models import Seat


def test_hold_then_book(seat, make_user):
    alice = make_user("alice")
    services.hold_seat(seat.id, alice)
    booking = services.confirm_booking(seat.id, alice, "key-alice-1")
    seat.refresh_from_db()
    assert seat.status == Seat.Status.BOOKED
    assert booking.user == alice


def test_cannot_hold_seat_held_by_someone_else(seat, make_user):
    services.hold_seat(seat.id, make_user("alice"))
    with pytest.raises(services.SeatUnavailable):
        services.hold_seat(seat.id, make_user("bob"))


def test_expired_hold_can_be_taken(seat, make_user):
    services.hold_seat(seat.id, make_user("alice"))
    Seat.objects.filter(id=seat.id).update(hold_expires_at=timezone.now() - timedelta(seconds=1))
    bob = make_user("bob")
    assert services.hold_seat(seat.id, bob).held_by == bob


def test_cannot_book_without_own_hold(seat, make_user):
    services.hold_seat(seat.id, make_user("alice"))
    with pytest.raises(services.SeatUnavailable):
        services.confirm_booking(seat.id, make_user("bob"), "key-bob-1")


def test_retry_with_same_key_returns_same_booking(seat, make_user):
    alice = make_user("alice")
    services.hold_seat(seat.id, alice)
    first = services.confirm_booking(seat.id, alice, "key-alice-1")
    again = services.confirm_booking(seat.id, alice, "key-alice-1")
    assert first.id == again.id
    assert Booking.objects.count() == 1


def test_key_reused_by_other_user_is_rejected(seat, make_user):
    alice = make_user("alice")
    services.hold_seat(seat.id, alice)
    services.confirm_booking(seat.id, alice, "key-shared-1")
    with pytest.raises(services.IdempotencyConflict):
        services.confirm_booking(seat.id, make_user("bob"), "key-shared-1")


def test_release_expired_holds(seat, make_user):
    services.hold_seat(seat.id, make_user("alice"))
    Seat.objects.filter(id=seat.id).update(hold_expires_at=timezone.now() - timedelta(seconds=1))
    assert services.release_expired_holds() == 1
    seat.refresh_from_db()
    assert seat.status == Seat.Status.FREE and seat.held_by is None
