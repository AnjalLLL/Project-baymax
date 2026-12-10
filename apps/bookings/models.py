from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.events.models import Seat


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed"
        CANCELLED = "cancelled"

    seat = models.ForeignKey(Seat, on_delete=models.PROTECT, related_name="bookings")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CONFIRMED)
    # Sent by the client; a retried request returns the first booking instead of a second one.
    idempotency_key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Last line of defence: Postgres refuses a second active booking for a seat,
            # even if application code has a bug.
            models.UniqueConstraint(
                fields=["seat"],
                condition=Q(status="confirmed"),
                name="one_confirmed_booking_per_seat",
            ),
        ]

    def __str__(self):
        return f"{self.seat} -> {self.user}"
