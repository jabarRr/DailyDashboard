"""The timetable import through the API, with the download replaced by a made-up feed."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import calendar_sync
from app.db import get_engine
from app.tables import CalendarFeed
from app.uni_calendar import FeedError
from tests.test_api import schedule

SECRET = "webcal://timetable.example/ical/very-secret-token"
SOON = (datetime.now(UTC) + timedelta(days=7)).replace(hour=10, minute=0, second=0, microsecond=0)
Serve = Callable[..., None]


def feed_of(*classes: tuple[str, datetime, str]) -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:test"]
    for uid, start, location in classes:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTART:{start:%Y%m%dT%H%M%SZ}",
            f"DTEND:{start + timedelta(hours=2):%Y%m%dT%H%M%SZ}",
            f"SUMMARY:{uid}",
            f"LOCATION:{location}",
            "END:VEVENT",
        ]
    return "\r\n".join([*lines, "END:VCALENDAR", ""]).encode()


LECTURE = ("lecture", SOON, "Room 1")
LAB = ("lab", SOON + timedelta(days=1), "Online")


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    def serve(*classes: tuple[str, datetime, str]) -> None:
        monkeypatch.setattr(calendar_sync, "download", lambda url: feed_of(*classes))

    return serve


def connect(client: TestClient) -> Any:
    response = client.put("/api/calendar", json={"url": SECRET})
    assert response.status_code == 200, response.text
    return response.json()


def sync(client: TestClient, only_if_stale: bool = False) -> Any:
    return client.post("/api/calendar/sync", json={"only_if_stale": only_if_stale}).json()


def classes(client: TestClient) -> list[Any]:
    return schedule(client, f"{datetime.now(UTC):%Y-%m-%d}", 28)


def test_import_then_sync_again_never_duplicates(client: TestClient, serve: Serve) -> None:
    serve(LECTURE, LAB)
    assert connect(client)["added"] == 2
    result = sync(client)
    assert (result["added"], result["changed"], result["removed"]) == (0, 0, 0)
    lecture, lab = classes(client)
    assert (lecture["kind"], lecture["travel_minutes"], lecture["location"]) == (
        "uni",
        105,
        "Room 1",
    )
    assert lab["travel_minutes"] == 0  # online


def test_moved_and_cancelled_classes(client: TestClient, serve: Serve) -> None:
    serve(LECTURE, LAB)
    connect(client)
    serve(("lecture", SOON + timedelta(hours=3), "Room 1"))
    result = sync(client)
    assert (result["added"], result["changed"], result["removed"]) == (0, 1, 1)
    assert len(classes(client)) == 1


def test_empty_feed_keeps_saved_classes(client: TestClient, serve: Serve) -> None:
    serve(LECTURE)
    connect(client)
    serve()
    assert "kept" in sync(client)["last_error"]
    assert len(classes(client)) == 1


def test_failed_download_keeps_saved_classes(
    client: TestClient, serve: Serve, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve(LECTURE)
    connect(client)

    def fail(url: str) -> bytes:
        raise FeedError("Couldn't download the timetable. Try again later")

    monkeypatch.setattr(calendar_sync, "download", fail)
    assert sync(client)["last_error"]
    assert len(classes(client)) == 1
    serve(LECTURE)
    assert sync(client)["last_error"] is None


def test_opening_the_app_only_syncs_when_stale(client: TestClient, serve: Serve) -> None:
    serve(LECTURE)
    connect(client)
    serve(LECTURE, LAB)
    assert len(classes(client)) == 1
    sync(client, only_if_stale=True)
    assert len(classes(client)) == 1
    with Session(get_engine()) as db:
        db.execute(update(CalendarFeed).values(last_synced_at=SOON - timedelta(days=8)))
        db.commit()
    sync(client, only_if_stale=True)
    assert len(classes(client)) == 2


def test_disconnecting_removes_classes(client: TestClient, serve: Serve) -> None:
    serve(LECTURE)
    connect(client)
    client.delete("/api/calendar")
    assert client.get("/api/calendar").json()["connected"] is False
    assert classes(client) == []


def test_link_is_encrypted_and_never_sent_back(client: TestClient, serve: Serve) -> None:
    serve(LECTURE)
    assert "secret" not in str(connect(client))
    assert "secret" not in client.get("/api/calendar").text
    with Session(get_engine()) as db:
        stored = db.scalars(select(CalendarFeed.url_encrypted)).one()
    assert "secret" not in stored
    assert calendar_sync.decrypt_url(stored) == SECRET.replace("webcal", "https")


def test_link_never_reaches_errors_or_logs(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    class Broken:
        def open(self, request: Any, timeout: int) -> None:
            raise URLError(f"cannot reach {request.full_url}")

    monkeypatch.setattr(calendar_sync, "build_opener", lambda *handlers: Broken())
    with caplog.at_level(logging.DEBUG):
        response = client.put("/api/calendar", json={"url": SECRET})
    assert response.status_code == 422
    assert "secret" not in response.text and "very-secret" not in caplog.text


@pytest.mark.parametrize("url", ["ftp://x.example/a", "timetable", "file:///etc/passwd"])
def test_only_web_links_are_accepted(client: TestClient, url: str) -> None:
    response = client.put("/api/calendar", json={"url": url})
    assert response.status_code == 422
