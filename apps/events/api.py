from datetime import datetime

from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja import Router, Schema

from .models import Event, Seat

router = Router(tags=["events"])


class EventOut(Schema):
    id: int
    name: str
    venue: str
    starts_at: datetime


class SeatOut(Schema):
    id: int
    label: str
    status: str


@router.get("/", response=list[EventOut], auth=None)
def list_events(request):
    return Event.objects.all()


@router.get("/{event_id}/seats", response=list[SeatOut], auth=None)
def list_seats(request, event_id: int):
    event = get_object_or_404(Event, id=event_id)
    now = timezone.now()
    seats = event.seats.only("id", "label", "status", "hold_expires_at")
    # An expired hold is free even before the cleanup task runs.
    return [
        {
            "id": s.id,
            "label": s.label,
            "status": Seat.Status.FREE
            if s.status == Seat.Status.HELD and s.hold_expires_at <= now
            else s.status,
        }
        for s in seats
    ]
