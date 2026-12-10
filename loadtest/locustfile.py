"""Load test: many users race for the same seats.

Run:  uv run locust -f loadtest/locustfile.py --host http://localhost:8000
Then check the database: no seat may have more than one confirmed booking.
"""

import random
import uuid

from locust import HttpUser, between, task

EVENT_ID = 1


class Buyer(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(5)
    def view_seat_map(self):
        self.client.get(f"/api/events/{EVENT_ID}/seats", name="/events/[id]/seats")

    # shortcut: booking tasks need a logged-in session; add a login step (or JWT)
    # once auth endpoints exist, then enable the hold/book tasks below.
    def try_book(self):
        seat_id = random.randint(1, 100)
        if self.client.post(f"/api/seats/{seat_id}/hold", name="/seats/[id]/hold").ok:
            self.client.post(
                f"/api/seats/{seat_id}/book",
                headers={"Idempotency-Key": uuid.uuid4().hex},
                name="/seats/[id]/book",
            )
