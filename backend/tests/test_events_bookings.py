from datetime import datetime, timedelta, timezone

import pytest
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_database_engine, get_db
from app.main import app
from app.models import User


@pytest.fixture
def client(tmp_path):
    engine = create_database_engine(f"sqlite:///{tmp_path / 'test.db'}", timeout=30)
    Base.metadata.create_all(bind=engine)
    sessions = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client, sessions
    app.dependency_overrides.clear()
    engine.dispose()


def credentials(client, email="user@example.com", admin=False):
    test_client, sessions = client
    password = "SafePassword!123"
    assert test_client.post("/api/auth/register", json={"email": email, "password": password}).status_code == 201
    if admin:
        with sessions() as session:
            session.query(User).filter_by(email=email).one().role = "ADMIN"
            session.commit()
    response = test_client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def event_payload(**overrides):
    payload = {
        "code": "CONF-2027", "name": "Cloud Summit", "venue": "Hall A", "category": "conference",
        "starts_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "ticket_price": "42.50", "available_seats": 8,
    }
    return payload | overrides


def test_events_require_auth_and_admin_for_mutations(client):
    test_client, _ = client
    user_headers = credentials(client)
    assert test_client.get("/api/events").status_code == 401
    assert test_client.post("/api/events", json=event_payload(), headers=user_headers).status_code == 403


def test_all_event_mutations_are_admin_only(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="nonadmin@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    assert test_client.put(f"/api/events/{event['id']}", json=event_payload(), headers=user_headers).status_code == 403
    assert test_client.delete(f"/api/events/{event['id']}", headers=user_headers).status_code == 403
    assert test_client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 1}, headers=user_headers).status_code == 403


def test_admin_creates_lists_searches_and_adds_seats(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    created = test_client.post("/api/events", json=event_payload(), headers=admin_headers)
    assert created.status_code == 201
    event_id = created.json()["id"]
    assert test_client.get("/api/events", headers=admin_headers).json()[0]["id"] == event_id
    assert len(test_client.get("/api/events/search?category=conference&min_price=40", headers=admin_headers).json()) == 1
    assert test_client.post(f"/api/events/{event_id}/add-seats", json={"seats": 3}, headers=admin_headers).json()["available_seats"] == 11


def test_event_code_must_be_unique(client):
    test_client, _ = client
    headers = credentials(client, admin=True)
    assert test_client.post("/api/events", json=event_payload(), headers=headers).status_code == 201
    assert test_client.post("/api/events", json=event_payload(name="Another"), headers=headers).status_code == 409


def test_admin_can_update_and_delete_event_without_bookings(client):
    test_client, _ = client
    headers = credentials(client, admin=True)
    event = test_client.post("/api/events", json=event_payload(), headers=headers).json()
    update_response = test_client.put(
        f"/api/events/{event['id']}",
        json=event_payload(name="Updated Summit", code=" summit-2027 "),
        headers=headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Summit"
    assert update_response.json()["code"] == "SUMMIT-2027"
    assert test_client.delete(f"/api/events/{event['id']}", headers=headers).status_code == 204
    assert test_client.get("/api/events", headers=headers).json() == []


def test_admin_cannot_delete_event_with_booking_history(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=user_headers)
    assert test_client.delete(f"/api/events/{event['id']}", headers=admin_headers).status_code == 409


def test_past_event_cannot_be_booked(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post(
        "/api/events",
        json=event_payload(starts_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat()),
        headers=admin_headers,
    ).json()
    assert test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=user_headers).status_code == 400


def test_invalid_seat_addition_is_rejected(client):
    test_client, _ = client
    headers = credentials(client, admin=True)
    event = test_client.post("/api/events", json=event_payload(), headers=headers).json()
    for value in (0, -2, 1.5, True):
        assert test_client.post(f"/api/events/{event['id']}/add-seats", json={"seats": value}, headers=headers).status_code == 422


def test_cancel_after_event_start_is_rejected(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    booking = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=user_headers).json()
    past_payload = event_payload(starts_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat())
    assert test_client.put(f"/api/events/{event['id']}", json=past_payload, headers=admin_headers).status_code == 200
    assert test_client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers).status_code == 400


def test_my_bookings_returns_only_the_current_users_records(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    owner_headers = credentials(client, email="owner@example.com")
    other_headers = credentials(client, email="other@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    booking = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=owner_headers).json()
    assert [item["id"] for item in test_client.get("/api/bookings/me", headers=owner_headers).json()] == [booking["id"]]
    assert test_client.get("/api/bookings/me", headers=other_headers).json() == []


def test_booking_decrements_seats_and_snapshots_price(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    response = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=user_headers)
    assert response.status_code == 201
    assert response.json()["total_price"] == "85.00"
    assert response.json()["status"] == "confirmed"
    updated = test_client.put(f"/api/events/{event['id']}", json=event_payload(ticket_price="99.00", available_seats=6), headers=admin_headers)
    assert updated.status_code == 200
    assert test_client.get("/api/bookings/me", headers=user_headers).json()[0]["total_price"] == "85.00"
    assert test_client.get("/api/events", headers=user_headers).json()[0]["available_seats"] == 6


def test_insufficient_seats_do_not_change_inventory(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(available_seats=1), headers=admin_headers).json()
    response = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=user_headers)
    assert response.status_code == 409
    assert test_client.get("/api/events", headers=user_headers).json()[0]["available_seats"] == 1


def test_booking_rejects_non_integer_ticket_count(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    assert test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1.5}, headers=user_headers).status_code == 422


def test_cancel_restores_seats_and_cannot_be_repeated(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    user_headers = credentials(client, email="buyer@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    booking = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=user_headers).json()
    cancelled = test_client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert test_client.get("/api/events", headers=user_headers).json()[0]["available_seats"] == 8
    assert test_client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers).status_code == 409


def test_booking_cannot_be_cancelled_by_another_user(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    owner_headers = credentials(client, email="owner@example.com")
    other_headers = credentials(client, email="other@example.com")
    event = test_client.post("/api/events", json=event_payload(), headers=admin_headers).json()
    booking = test_client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=owner_headers).json()
    assert test_client.post(f"/api/bookings/{booking['id']}/cancel", headers=other_headers).status_code == 403


def test_concurrent_bookings_never_oversell(client):
    test_client, _ = client
    admin_headers = credentials(client, admin=True)
    event = test_client.post("/api/events", json=event_payload(available_seats=3), headers=admin_headers).json()
    buyer_headers = [credentials(client, email=f"buyer{index}@example.com") for index in range(8)]

    def book(headers):
        return test_client.post(
            f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=headers
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(book, buyer_headers))

    assert sum(response.status_code == 201 for response in responses) == 3
    assert all(response.status_code in {201, 409} for response in responses)
    assert test_client.get("/api/events", headers=admin_headers).json()[0]["available_seats"] == 0
