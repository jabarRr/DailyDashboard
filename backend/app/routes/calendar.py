from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from app.calendar_sync import apply_classes, encrypt_url, fetch_classes, normalise_url, sync
from app.db import Db
from app.schemas import CalendarIn, CalendarOut, SyncIn
from app.tables import CalendarFeed, Event
from app.uni_calendar import FeedError

router = APIRouter(prefix="/calendar")

STALE_AFTER = timedelta(hours=6)


def _status(feed: CalendarFeed | None) -> CalendarOut:
    # The link itself is never sent back.
    if not feed:
        return CalendarOut(connected=False)
    return CalendarOut(
        connected=True,
        last_synced_at=feed.last_synced_at,
        last_error=feed.last_error,
        added=feed.last_added,
        changed=feed.last_changed,
        removed=feed.last_removed,
    )


@router.get("")
def get_calendar(db: Db) -> CalendarOut:
    return _status(db.scalar(select(CalendarFeed)))


@router.put("")
def connect_calendar(body: CalendarIn, db: Db) -> CalendarOut:
    """Checks the link works before saving it, then imports the classes."""
    now = datetime.now(UTC)
    try:
        url = normalise_url(body.url.get_secret_value())
        encrypted = encrypt_url(url)
        classes = fetch_classes(url, now)
        feed = db.scalar(select(CalendarFeed)) or CalendarFeed(id=1)
        feed.url_encrypted, feed.last_synced_at = encrypted, now
        db.add(feed)
        db.flush()
        apply_classes(db, feed, classes, now)
    except FeedError as error:
        db.rollback()
        raise HTTPException(422, str(error)) from None
    db.commit()
    return _status(feed)


@router.post("/sync")
def sync_calendar(body: SyncIn, db: Db) -> CalendarOut:
    feed = db.scalar(select(CalendarFeed))
    if feed:
        fresh = datetime.now(UTC) - feed.last_synced_at < STALE_AFTER
        if not (body.only_if_stale and fresh):
            sync(db, feed)
    return _status(feed)


@router.delete("", status_code=204)
def disconnect_calendar(db: Db) -> None:
    """Forgets the link and removes the classes it imported."""
    db.execute(delete(CalendarFeed))
    db.execute(delete(Event).where(Event.source == "uni"))
    db.commit()
