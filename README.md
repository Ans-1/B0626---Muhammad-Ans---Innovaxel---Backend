# Event Registration System API

**Innovaxel Backend Internship Assessment — Muhammad Ans**

A REST API for managing events and user registrations with real-world constraints: seat limits, duplicate prevention, and race condition protection.

---

## Tech Stack

| Layer | Tool |
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy 2.x |
| Database | SQLite (via `events.db`) |
| Validation | Pydantic v2 |
| Testing | pytest + httpx |

---

## Project Structure

```
app/
├── main.py                   # FastAPI app, table creation on startup
├── database.py               # Engine, session, get_db dependency
├── models.py                 # SQLAlchemy ORM models (Events, Registrations)
├── schemas.py                # Pydantic request/response schemas
├── routers/
│   ├── events.py             # GET/POST /events
│   └── registrations.py      # POST/DELETE /registrations
└── services/
    ├── event_service.py      # Event business logic
    └── registration_service.py  # Registration logic + locking
tests/
├── conftest.py               # Test DB setup, fixtures
└── test_api.py               # 17 test cases
```

---

## Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
uvicorn app.main:app --reload

# 3. Open interactive docs
# http://127.0.0.1:8000/docs
```

---

## API Endpoints

### Events

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/events/` | Create a new event |
| `GET` | `/events/` | List all events (with optional filters) |
| `GET` | `/events/{event_id}` | Get a single event |

**Create Event** — `POST /events/`
```json
{
  "name": "PyCon 2026",
  "total_seats": 100,
  "event_date": "2026-09-15T10:00:00+00:00"
}
```

**List Events** — `GET /events/?upcoming_only=true&sort_by_date=true`

### Registrations

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/registrations/` | Register a user for an event |
| `DELETE` | `/registrations/{id}?user_name=Alice` | Cancel a registration |

**Register** — `POST /registrations/`
```json
{
  "event_id": "uuid-here",
  "user_name": "Alice"
}
```

**Cancel** — `DELETE /registrations/{registration_id}?user_name=Alice`

---

## Key Design Decisions

### 1. Race Condition Prevention (`SELECT FOR UPDATE`)

The critical overbooking problem: two simultaneous requests both check seats, both see 1 available, both register — result: -1 seats.

Fix: `registration_service.py` uses SQLAlchemy's `.with_for_update()` to acquire a row-level lock on the event before reading seat count. Any concurrent request blocks until the first transaction commits.

```python
event = (
    db.query(Event)
    .filter(Event.id == data.event_id)
    .with_for_update()   # row lock
    .first()
)
```

### 2. Soft Delete (not Hard Delete)

Cancellations flip `is_cancelled = True` instead of deleting the row. This gives us:
- **Audit trail**: exact timestamp of cancellation is stored
- **Dispute resolution**: can prove who cancelled and when
- **Seat freeing**: `available_seats` is computed dynamically from active registrations, so it updates automatically

### 3. Seat Count is Always Computed

`available_seats` is a Python `@property` on the `Event` model — never a stored column. This avoids the two-source-of-truth problem where a stored count can drift out of sync with actual registrations under concurrent writes.

### 4. Validation is Two-Layer

- **Pydantic** catches malformed requests before they hit the DB (negative seats, blank names, past dates)
- **Service layer** enforces business rules (duplicate registrations, full events, wrong user cancelling)
- **Database** has a `unique` constraint on event names as a final safety net

---

## Run Tests

```bash
pytest tests/ -v
```

All 17 tests pass, covering:
- Event creation with validation
- Seat decrement on registration
- Duplicate registration rejection
- Full event rejection
- Cancellation and seat freeing
- Double-cancel rejection
- Re-registration after cancellation
