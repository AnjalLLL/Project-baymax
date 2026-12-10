from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "seat", "user", "status", "created_at"]
    list_filter = ["status"]
    list_select_related = ["seat__event", "user"]
    readonly_fields = ["idempotency_key", "created_at"]
