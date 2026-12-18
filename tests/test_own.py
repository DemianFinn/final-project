from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000/api/v1"


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL, timeout=15) as client:
        yield client


def login(client, username):
    response = client.post(
        "/auth/token", json={"username": username, "password": f"{username}-secret"}
    )

    assert response.status_code == 200

    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_room(client, active=True):
    response = client.post(
        "/resources",
        headers=login(client, "admin"),
        json={
            "name": f"Test room {uuid4().hex[:8]}",
            "capacity": 10,
            "is_active": active,
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def add_equipment(client, room_id, name, username="admin"):
    return client.post(
        f"/resources/{room_id}/equipment",
        headers=login(client, username),
        json={"name": name},
    )


# Тесты оборудования


def test_add_equipment(client):
    room_id = create_room(client)

    response = add_equipment(client, room_id, "projector")

    assert response.status_code == 201
    assert response.json()["name"] == "projector"

    listing = client.get(
        f"/resources/{room_id}/equipment", headers=login(client, "alice")
    )

    assert listing.status_code == 200
    assert listing.json()["data"][0]["name"] == "projector"


def test_duplicate_equipment(client):
    room_id = create_room(client)

    assert add_equipment(client, room_id, "projector").status_code == 201

    response = add_equipment(client, room_id, "projector")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EQUIPMENT_ALREADY_EXISTS"


def test_equipment_in_inactive_room(client):
    room_id = create_room(client, active=False)

    response = add_equipment(client, room_id, "whiteboard")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RESOURCE_INACTIVE"


def test_employee_cannot_add_equipment(client):
    room_id = create_room(client)

    response = add_equipment(client, room_id, "projector", username="alice")

    assert response.status_code == 403


def test_filter_by_equipment(client):
    room_id = create_room(client)
    empty_room_id = create_room(client)

    assert add_equipment(client, room_id, "video_conference").status_code == 201

    response = client.get(
        "/equipment/resources",
        headers=login(client, "alice"),
        params={"name": "video_conference", "limit": 100},
    )

    assert response.status_code == 200

    ids = [room["id"] for room in response.json()["data"]]

    assert room_id in ids
    assert empty_room_id not in ids


# Тесты основного сервиса


def test_wrong_password(client):
    response = client.post(
        "/auth/token", json={"username": "alice", "password": "wrong-password"}
    )

    assert response.status_code == 401


def test_invalid_capacity(client):
    response = client.post(
        "/resources",
        headers=login(client, "admin"),
        json={"name": "Invalid room", "capacity": 0},
    )

    assert response.status_code == 422


def test_inactive_resources_filter(client):
    create_room(client, active=False)

    response = client.get(
        "/resources",
        headers=login(client, "alice"),
        params={"is_active": False, "limit": 100},
    )

    assert response.status_code == 200
    assert response.json()["data"]

    for room in response.json()["data"]:
        assert room["is_active"] is False


def test_empty_room_availability(client):
    room_id = create_room(client)

    day = datetime.now(timezone.utc).date() + timedelta(days=7)

    response = client.get(
        f"/resources/{room_id}/availability",
        headers=login(client, "alice"),
        params={"date": day.isoformat()},
    )

    assert response.status_code == 200

    slots = response.json()["slots"]

    assert len(slots) == 1

    start = datetime.fromisoformat(slots[0]["starts_at"])
    end = datetime.fromisoformat(slots[0]["ends_at"])

    assert end - start == timedelta(hours=24)


def test_idempotency_after_cancellation(client):
    room_id = create_room(client)

    day = datetime.now(timezone.utc).date() + timedelta(days=7)

    while day.weekday() >= 5:
        day += timedelta(days=1)

    headers = login(client, "alice")
    headers["Idempotency-Key"] = str(uuid4())

    payload = {
        "resource_id": room_id,
        "starts_at": f"{day}T10:00:00+03:00",
        "ends_at": f"{day}T11:00:00+03:00",
    }

    first = client.post("/bookings", headers=headers, json=payload)

    assert first.status_code == 201

    booking_id = first.json()["id"]

    cancelled = client.post(f"/bookings/{booking_id}/cancel", headers=headers)

    assert cancelled.status_code == 200

    repeated = client.post("/bookings", headers=headers, json=payload)

    assert repeated.status_code == 201
    assert repeated.json() == first.json()
