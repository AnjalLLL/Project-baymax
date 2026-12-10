from ninja import NinjaAPI

from apps.bookings.api import router as bookings_router
from apps.events.api import router as events_router

api = NinjaAPI(title="Baymax Booking API", version="1")
api.add_router("/events", events_router)
api.add_router("/seats", bookings_router)


@api.get("/health", auth=None)
def health(request):
    return {"status": "ok"}
