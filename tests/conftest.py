from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import Event, Seat


@pytest.fixture
def event(db):
    return Event.objects.create(
        name="Test Concert", venue="Dasarath Stadium", starts_at=timezone.now() + timedelta(days=7)
    )


@pytest.fixture
def seat(event):
    return Seat.objects.create(event=event, label="A12")


@pytest.fixture
def make_user(db):
    def make(name):
        return User.objects.create_user(username=name, password="pw-for-tests")

    return make
