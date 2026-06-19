"""
Tests for the Event Registration System.
Run with:  pytest tests/ -v
"""

FUTURE_DATE = "2099-12-31T10:00:00+00:00"
PAST_DATE   = "2000-01-01T10:00:00+00:00"


def make_event(client, name="PyCon", seats=10, date=FUTURE_DATE):
    return client.post("/events/", json={
        "name": name,
        "total_seats": seats,
        "event_date": date,
    })


def make_registration(client, event_id, user="Alice"):
    return client.post("/registrations/", json={
        "event_id": event_id,
        "user_name": user,
    })


class TestCreateEvent:
    def test_create_event_success(self, client):
        r = make_event(client)
        assert r.status_code == 201
        data = r.json()
        assert data["name"] == "PyCon"
        assert data["total_seats"] == 10
        assert data["available_seats"] == 10
        assert data["total_registrations"] == 0

    def test_duplicate_name_rejected(self, client):
        make_event(client, name="PyCon")
        r = make_event(client, name="PyCon")
        assert r.status_code == 400
        assert "already exists" in r.json()["detail"]

    def test_past_date_rejected(self, client):
        r = make_event(client, date=PAST_DATE)
        assert r.status_code == 422

    def test_zero_seats_rejected(self, client):
        r = make_event(client, seats=0)
        assert r.status_code == 422

    def test_negative_seats_rejected(self, client):
        r = make_event(client, seats=-5)
        assert r.status_code == 422


class TestListEvents:
    def test_list_returns_all_events(self, client):
        make_event(client, name="PyCon")
        make_event(client, name="DjangoCon")
        r = client.get("/events/")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_upcoming_only_filter(self, client):
        make_event(client, name="Future Event", date="2099-06-01T10:00:00+00:00")
        r = client.get("/events/?upcoming_only=true")
        assert r.status_code == 200
        assert len(r.json()) == 1


class TestRegisterUser:
    def test_register_success(self, client):
        event_id = make_event(client).json()["id"]
        r = make_registration(client, event_id, user="Alice")
        assert r.status_code == 201
        assert r.json()["user_name"] == "Alice"
        assert r.json()["is_cancelled"] == False

    def test_available_seats_decrements(self, client):
        event_id = make_event(client, seats=5).json()["id"]
        make_registration(client, event_id, user="Alice")
        make_registration(client, event_id, user="Bob")
        event = client.get(f"/events/{event_id}").json()
        assert event["available_seats"] == 3
        assert event["total_registrations"] == 2

    def test_duplicate_registration_rejected(self, client):
        event_id = make_event(client).json()["id"]
        make_registration(client, event_id, user="Alice")
        r = make_registration(client, event_id, user="Alice")
        assert r.status_code == 400
        assert "already registered" in r.json()["detail"]

    def test_full_event_rejected(self, client):
        event_id = make_event(client, seats=1).json()["id"]
        make_registration(client, event_id, user="Alice")
        r = make_registration(client, event_id, user="Bob")
        assert r.status_code == 400
        assert "full" in r.json()["detail"]

    def test_nonexistent_event_rejected(self, client):
        r = make_registration(client, "nonexistent-id")
        assert r.status_code == 400
        assert "not found" in r.json()["detail"]


class TestCancelRegistration:
    def test_cancel_success(self, client):
        event_id = make_event(client, seats=1).json()["id"]
        reg_id = make_registration(client, event_id, user="Alice").json()["id"]
        r = client.delete(f"/registrations/{reg_id}?user_name=Alice")
        assert r.status_code == 200
        assert r.json()["is_cancelled"] == True
        assert r.json()["cancelled_at"] is not None

    def test_seat_freed_after_cancel(self, client):
        event_id = make_event(client, seats=1).json()["id"]
        reg_id = make_registration(client, event_id, user="Alice").json()["id"]
        assert client.get(f"/events/{event_id}").json()["available_seats"] == 0
        client.delete(f"/registrations/{reg_id}?user_name=Alice")
        assert client.get(f"/events/{event_id}").json()["available_seats"] == 1

    def test_wrong_user_cannot_cancel(self, client):
        event_id = make_event(client).json()["id"]
        reg_id = make_registration(client, event_id, user="Alice").json()["id"]
        r = client.delete(f"/registrations/{reg_id}?user_name=Bob")
        assert r.status_code == 400
        assert "own" in r.json()["detail"]

    def test_double_cancel_rejected(self, client):
        event_id = make_event(client).json()["id"]
        reg_id = make_registration(client, event_id, user="Alice").json()["id"]
        client.delete(f"/registrations/{reg_id}?user_name=Alice")
        r = client.delete(f"/registrations/{reg_id}?user_name=Alice")
        assert r.status_code == 400
        assert "already cancelled" in r.json()["detail"]

    def test_cancelled_user_can_re_register(self, client):
        event_id = make_event(client, seats=1).json()["id"]
        reg_id = make_registration(client, event_id, user="Alice").json()["id"]
        client.delete(f"/registrations/{reg_id}?user_name=Alice")
        r = make_registration(client, event_id, user="Alice")
        assert r.status_code == 201
