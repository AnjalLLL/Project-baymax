import pytest


@pytest.fixture
def client_as(client, make_user):
    def login(name):
        client.force_login(make_user(name))
        return client

    return login


def test_health(client, db):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_seat_map_is_public(client, seat):
    res = client.get(f"/api/events/{seat.event_id}/seats")
    assert res.status_code == 200
    assert res.json() == [{"id": seat.id, "label": "A12", "status": "free"}]


def test_hold_requires_login(client, seat):
    assert client.post(f"/api/seats/{seat.id}/hold").status_code == 401


def test_hold_and_book_over_api(client_as, seat):
    c = client_as("alice")
    assert c.post(f"/api/seats/{seat.id}/hold").status_code == 200
    res = c.post(f"/api/seats/{seat.id}/book", headers={"Idempotency-Key": "abc-12345"})
    assert res.status_code == 200
    assert res.json()["status"] == "confirmed"


def test_book_without_hold_is_409(client_as, seat):
    res = client_as("bob").post(
        f"/api/seats/{seat.id}/book", headers={"Idempotency-Key": "abc-12345"}
    )
    assert res.status_code == 409
