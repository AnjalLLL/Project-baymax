from datetime import datetime

from django.shortcuts import get_object_or_404
from ninja import Header, Router, Schema, Status
from ninja.security import django_auth

from apps.events.models import Seat

from . import services

router = Router(tags=["bookings"], auth=django_auth)


class HoldOut(Schema):
    seat_id: int
    hold_expires_at: datetime


class BookingOut(Schema):
    booking_id: int
    seat_id: int
    status: str


class Error(Schema):
    detail: str


@router.post("/{seat_id}/hold", response={200: HoldOut, 409: Error})
def hold(request, seat_id: int):
    get_object_or_404(Seat, id=seat_id)
    try:
        seat = services.hold_seat(seat_id, request.user)
    except services.SeatUnavailable:
        return Status(409, {"detail": "Seat is not available."})
    return {"seat_id": seat.id, "hold_expires_at": seat.hold_expires_at}


@router.post("/{seat_id}/book", response={200: BookingOut, 409: Error, 422: Error})
def book(request, seat_id: int, idempotency_key: str = Header(..., alias="Idempotency-Key")):
    if not 8 <= len(idempotency_key) <= 64:
        return Status(422, {"detail": "Idempotency-Key must be 8 to 64 characters."})
    get_object_or_404(Seat, id=seat_id)
    try:
        booking = services.confirm_booking(seat_id, request.user, idempotency_key)
    except services.SeatUnavailable:
        return Status(409, {"detail": "Hold the seat first, or your hold has expired."})
    except services.IdempotencyConflict:
        return Status(409, {"detail": "Idempotency-Key already used."})
    return {"booking_id": booking.id, "seat_id": booking.seat_id, "status": booking.status}
