# Project Baymax: concurrent ticket booking

A Django ticket booking system built to answer one question: **when thousands of people click
"Book seat A12" at the same moment, how do you make sure exactly one gets it?**

## How concurrency is handled

| Layer | What it does | Where |
|---|---|---|
| Database constraints | Postgres refuses a second confirmed booking for a seat, even if app code has a bug | `apps/bookings/models.py` |
| Row locks | `select_for_update(nowait=True)` lets one request hold a seat; the others fail fast with 409 | `apps/bookings/services.py` |
| Time-limited holds | A hold lasts `SEAT_HOLD_MINUTES`; expired holds count as free and a Celery beat job releases them | `services.py`, `tasks.py` |
| Idempotency keys | Retries and double clicks with the same `Idempotency-Key` return the same booking | `services.confirm_booking` |
| Rate limiting | Nginx limits hold and book calls per IP before they reach Django | `docker/nginx.conf` |

Proof: `tests/test_concurrency.py` releases 30 threads at the same instant against one seat and
asserts exactly one wins.

## Architecture

```
config/            settings (base/dev/test/prod), urls, API root, Celery app
apps/accounts/     custom User model
apps/events/       Event, Seat, public seat map API
apps/bookings/     Booking model, services.py (all booking rules), API, Celery tasks
tests/             unit, API and concurrency tests (pytest)
loadtest/          Locust load test
docker/            Nginx config
```

Views stay thin; every seat state change goes through `apps/bookings/services.py`.

## Run it

With Docker:

```bash
cp .env.example .env    # set DJANGO_SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
docker compose exec web python manage.py createsuperuser
```

App: http://localhost:8080 · API docs: http://localhost:8080/api/docs · Admin: /admin

Locally (needs Postgres on :5432, e.g. `docker compose up db redis`):

```bash
export DATABASE_URL=postgres://baymax:<your POSTGRES_PASSWORD>@localhost:5432/baymax
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
uv run pytest
```

## API

| Method | Path | Auth |
|---|---|---|
| GET | `/api/events/` | public |
| GET | `/api/events/{id}/seats` | public |
| POST | `/api/seats/{id}/hold` | login |
| POST | `/api/seats/{id}/book` + `Idempotency-Key` header | login |

## Roadmap

- [ ] JWT auth for the API
- [ ] Live seat map over WebSockets (Django Channels)
- [ ] Redis waiting room for sale openings
- [ ] Standing-room tickets with an atomic counter
- [ ] Optimistic vs pessimistic locking benchmark
- [ ] Locust results (RPS, p95, overbookings = 0) in this README
- [ ] HTMX + Tailwind booking screens
