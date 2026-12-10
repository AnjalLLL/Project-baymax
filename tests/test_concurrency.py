"""Many users hit the same seat at the same moment. Exactly one may win."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection

from apps.bookings import services
from apps.bookings.models import Booking

THREADS = 30


def _race(fn, args_list):
    barrier = threading.Barrier(len(args_list))

    def run(args):
        try:
            barrier.wait()  # release every thread at the same instant
            fn(*args)
            return "ok"
        except services.SeatUnavailable:
            return "taken"
        finally:
            connection.close()  # each thread has its own DB connection

    with ThreadPoolExecutor(len(args_list)) as pool:
        return list(pool.map(run, args_list))


@pytest.mark.django_db(transaction=True)
def test_only_one_user_can_hold_a_seat(seat, make_user):
    users = [make_user(f"user{i}") for i in range(THREADS)]
    results = _race(services.hold_seat, [(seat.id, u) for u in users])
    assert results.count("ok") == 1


@pytest.mark.django_db(transaction=True)
def test_same_request_retried_in_parallel_books_once(seat, make_user):
    alice = make_user("alice")
    services.hold_seat(seat.id, alice)
    results = _race(services.confirm_booking, [(seat.id, alice, "same-key-123")] * THREADS)
    assert results.count("ok") == THREADS  # every retry gets the same booking back
    assert Booking.objects.count() == 1
