from django.contrib import admin

from .models import Event, Seat


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["name", "venue", "starts_at"]
    search_fields = ["name", "venue"]


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ["label", "event", "status", "held_by", "hold_expires_at"]
    list_filter = ["status", "event"]
    list_select_related = ["event", "held_by"]
