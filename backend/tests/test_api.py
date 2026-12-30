from datetime import UTC, datetime, timedelta
from typing import Any

from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import get_engine
from app.main import app
from app.tables import DeviceSession
from tests.conftest import PASSPHRASE

GYM = {"title": "Gym", "start": "18:00", "end": "19:00"}


def schedule(client: TestClient, start: str = "2027-01-11", days: int = 14) -> list[Any]:
    response = client.get("/api/schedule", params={"start": start, "days": days})
    assert response.status_code == 200
    return list(response.json())


def add_shift(client: TestClient, date: str, start: str = "16:00", end: str = "22:00") -> int:
    body = {"shifts": [{"date": date, "start": start, "end": end}]}
    return int(client.post("/api/shifts", json=body).status_code)


def place_id(client: TestClient, kind: str) -> int:
    places = client.get("/api/places").json()
    return next(int(p["id"]) for p in places if p["kind"] == kind)


def test_tables_match_migrations(migrated: AlembicConfig) -> None:
    command.check(migrated)


# Sign-in


def test_every_other_route_needs_a_session(anonymous: TestClient) -> None:
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        if path in {"/api/login", "/api/health"}:
            continue
        url = path
        for name in ("place_id", "event_id", "rule_id", "device_id"):
            url = url.replace(f"{{{name}}}", "1")
        for method in operations:
            assert anonymous.request(method, url).status_code == 401, (method, path)
            checked += 1
    assert checked > 15


def test_cookie_is_locked_down(anonymous: TestClient) -> None:
    body = {"passphrase": PASSPHRASE, "device_name": "iPhone"}
    cookie = anonymous.post("/api/login", json=body).headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie


def test_only_a_hash_of_the_token_is_stored(client: TestClient) -> None:
    with Session(get_engine()) as db:
        stored = db.scalars(select(DeviceSession.token_hash)).one()
    assert stored != client.cookies["session"]


def test_wrong_passphrases_are_limited(anonymous: TestClient) -> None:
    wrong = {"passphrase": "nope", "device_name": "x"}
    codes = [anonymous.post("/api/login", json=wrong).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    right = {"passphrase": PASSPHRASE, "device_name": "x"}
    assert anonymous.post("/api/login", json=right).status_code == 429


def test_expired_session_is_rejected(client: TestClient) -> None:
    with Session(get_engine()) as db:
        db.execute(update(DeviceSession).values(expires_at=datetime.now(UTC) - timedelta(days=1)))
        db.commit()
    assert client.get("/api/places").status_code == 401


def test_logging_out_ends_the_session(client: TestClient) -> None:
    token = client.cookies["session"]
    assert client.post("/api/logout").status_code == 204
    client.cookies.set("session", token)
    assert client.get("/api/places").status_code == 401


def test_signing_out_another_device(client: TestClient) -> None:
    client.cookies.clear()
    client.post("/api/login", json={"passphrase": PASSPHRASE, "device_name": "Laptop"})
    devices = client.get("/api/devices").json()
    assert [(d["device_name"], d["current"]) for d in devices] == [
        ("Laptop", True),
        ("Test", False),
    ]
    client.delete(f"/api/devices/{devices[1]['id']}")
    assert len(client.get("/api/devices").json()) == 1


# Places


def test_uni_and_work_exist_and_cannot_be_deleted(client: TestClient) -> None:
    places = client.get("/api/places").json()
    assert {p["kind"]: p["travel_minutes"] for p in places} == {"uni": 105, "work": 60}
    assert client.delete(f"/api/places/{place_id(client, 'uni')}").status_code == 409


def test_place_in_use_cannot_be_deleted(client: TestClient) -> None:
    gym = client.post("/api/places", json={"name": "Gym", "travel_minutes": 15}).json()["id"]
    activity = client.post(
        "/api/activities", json={**GYM, "date": "2027-01-12", "place_id": gym}
    ).json()
    assert client.delete(f"/api/places/{gym}").status_code == 409
    client.delete(f"/api/activities/{activity}")
    assert client.delete(f"/api/places/{gym}").status_code == 204


def test_usable_travel_cannot_exceed_the_journey(client: TestClient) -> None:
    body = {"name": "Library", "travel_minutes": 10, "usable_minutes": 20}
    assert client.post("/api/places", json=body).status_code == 422


# Shifts


def test_add_a_week_of_shifts(client: TestClient) -> None:
    shifts = [
        {"date": "2027-01-12", "start": "16:00", "end": "22:00"},
        {"date": "2027-01-15", "start": "18:00", "end": "00:30"},
    ]
    assert client.post("/api/shifts", json={"shifts": shifts}).json() == 2
    first, second = schedule(client)
    assert (first["date"], first["start"], first["end"]) == ("2027-01-12", "16:00:00", "22:00:00")
    assert first["travel_minutes"] == 60 and not first["ends_next_day"]
    assert second["date"] == "2027-01-15" and second["ends_next_day"]


def test_one_duplicate_means_no_shifts_are_added(client: TestClient) -> None:
    assert add_shift(client, "2027-01-12") == 201
    shifts = [
        {"date": "2027-01-13", "start": "16:00", "end": "22:00"},
        {"date": "2027-01-12", "start": "16:00", "end": "21:00"},
    ]
    assert client.post("/api/shifts", json={"shifts": shifts}).status_code == 409
    assert len(schedule(client)) == 1


def test_edit_and_delete_a_shift(client: TestClient) -> None:
    add_shift(client, "2027-01-12")
    event_id = schedule(client)[0]["event_id"]
    body = {"date": "2027-01-13", "start": "12:00", "end": "17:00"}
    assert client.put(f"/api/shifts/{event_id}", json=body).status_code == 204
    assert schedule(client)[0]["start"] == "12:00:00"
    assert client.delete(f"/api/shifts/{event_id}").status_code == 204
    assert schedule(client) == []


def test_zero_length_shift_is_rejected(client: TestClient) -> None:
    assert add_shift(client, "2027-01-12", "16:00", "16:00") == 422


# Activities


def test_travel_comes_from_the_place_unless_overridden(client: TestClient) -> None:
    uni = place_id(client, "uni")
    client.post("/api/activities", json={**GYM, "date": "2027-01-12", "place_id": uni})
    client.post(
        "/api/activities",
        json={**GYM, "date": "2027-01-13", "place_id": uni, "travel_minutes": 5},
    )
    client.post("/api/activities", json={**GYM, "date": "2027-01-14"})
    assert [item["travel_minutes"] for item in schedule(client)] == [105, 5, 0]


def test_shift_routes_cannot_touch_activities(client: TestClient) -> None:
    activity = client.post("/api/activities", json={**GYM, "date": "2027-01-12"}).json()
    assert client.delete(f"/api/shifts/{activity}").status_code == 404


def test_unknown_place_is_rejected(client: TestClient) -> None:
    body = {**GYM, "date": "2027-01-12", "place_id": 999999}
    assert client.post("/api/activities", json=body).status_code == 422


def test_weekly_activity_can_skip_a_date(client: TestClient) -> None:
    rule = client.post(
        "/api/activity-rules", json={**GYM, "weekdays": [1, 3], "starts_on": "2027-01-12"}
    ).json()
    client.post(f"/api/activity-rules/{rule}/skip", json={"date": "2027-01-14"})
    assert [item["date"] for item in schedule(client)] == ["2027-01-12", "2027-01-19", "2027-01-21"]
    client.delete(f"/api/activity-rules/{rule}")
    assert schedule(client) == []


def test_weekly_activity_keeps_its_time_when_the_clocks_change(client: TestClient) -> None:
    client.post("/api/activity-rules", json={**GYM, "weekdays": [5], "starts_on": "2027-03-20"})
    items = schedule(client, "2027-03-20", 15)
    assert [item["start"] for item in items] == ["18:00:00"] * 3


# Weekly shifts. 2027-01-16 and 17 are a weekend.

WEEKENDS = {
    "kind": "work",
    "title": "Shift",
    "weekdays": [5, 6],
    "start": "09:00",
    "end": "16:30",
    "starts_on": "2027-01-11",
}


def add_weekends(client: TestClient) -> int:
    return int(client.post("/api/activity-rules", json=WEEKENDS).json())


def test_weekend_shifts_repeat_with_work_travel(client: TestClient) -> None:
    add_weekends(client)
    items = schedule(client)
    assert [i["date"][-2:] for i in items] == ["16", "17", "23", "24"]
    assert {(i["kind"], i["start"], i["end"], i["travel_minutes"]) for i in items} == {
        ("work", "09:00:00", "16:30:00", 60)
    }


def test_changing_one_weekend_leaves_the_rest(client: TestClient) -> None:
    rule = add_weekends(client)
    body = {
        "date": "2027-01-16",
        "to": {"date": "2027-01-16", "start": "10:00", "end": "14:00"},
    }
    assert client.post(f"/api/activity-rules/{rule}/move", json=body).status_code == 204
    assert [i["start"] for i in schedule(client)] == ["10:00:00"] + ["09:00:00"] * 3


def test_extra_shift_cannot_overlap_a_weekly_one(client: TestClient) -> None:
    add_weekends(client)
    assert add_shift(client, "2027-01-16", "12:00", "18:00") == 409
    assert add_shift(client, "2027-01-15", "20:00", "10:00") == 409  # runs into Saturday
    assert add_shift(client, "2027-01-16", "16:30", "20:00") == 201
    assert add_shift(client, "2027-01-13", "12:00", "18:00") == 201


def test_moving_onto_another_shift_changes_nothing(client: TestClient) -> None:
    rule = add_weekends(client)
    body = {
        "date": "2027-01-16",
        "to": {"date": "2027-01-17", "start": "10:00", "end": "14:00"},
    }
    assert client.post(f"/api/activity-rules/{rule}/move", json=body).status_code == 409
    assert len(schedule(client)) == 4
