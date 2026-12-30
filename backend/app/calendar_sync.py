"""Downloads the university calendar and brings the saved classes into line with it."""

from datetime import UTC, datetime, timedelta
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_config
from app.tables import CalendarFeed, Event, Place
from app.uni_calendar import FeedError, UniClass, classify_change, parse_feed

LOOK_BACK = timedelta(days=30)
LOOK_AHEAD = timedelta(days=400)
MAX_BYTES = 10_000_000


def normalise_url(url: str) -> str:
    """Calendar links often start with webcal://, which is https by another name."""
    url = url.strip()
    if url.lower().startswith(("webcal://", "http://")):
        url = "https://" + url.split("://", 1)[1]
    if not url.lower().startswith("https://") or not urlsplit(url).hostname:
        raise FeedError("That doesn't look like a calendar link")
    return url


def _cipher() -> Fernet:
    try:
        return Fernet(get_config().feed_key)
    except ValueError:
        raise FeedError("FEED_KEY isn't set up. See DEPLOY.md") from None


def encrypt_url(url: str) -> str:
    return _cipher().encrypt(url.encode()).decode()


def decrypt_url(stored: str) -> str:
    try:
        return _cipher().decrypt(stored.encode()).decode()
    except InvalidToken:
        raise FeedError("The saved link can't be read any more. Paste it again") from None


class _HttpsOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        if not newurl.lower().startswith("https://"):
            raise URLError("redirected away from https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "calendar-sync", "Accept": "text/calendar, */*"})
    try:
        with build_opener(_HttpsOnly).open(request, timeout=20) as response:
            content = bytes(response.read(MAX_BYTES + 1))
    except (OSError, ValueError):
        # `from None` drops the original error, which can contain the secret address.
        raise FeedError("Couldn't download the timetable. Try again later") from None
    if len(content) > MAX_BYTES:
        raise FeedError("That calendar is too big to import")
    return content


def fetch_classes(url: str, now: datetime) -> list[UniClass]:
    return parse_feed(download(url), (now - LOOK_BACK).date(), (now + LOOK_AHEAD).date())


def sync(db: Session, feed: CalendarFeed) -> None:
    """Syncs and records how it went. Saved classes are kept if anything goes wrong."""
    now = datetime.now(UTC)
    try:
        classes = fetch_classes(decrypt_url(feed.url_encrypted), now)
        apply_classes(db, feed, classes, now)
    except FeedError as error:
        db.rollback()
        feed.last_error = str(error)
    db.commit()


def apply_classes(db: Session, feed: CalendarFeed, classes: list[UniClass], now: datetime) -> None:
    # Two devices may sync at once. The second waits here, then finds nothing to change.
    db.refresh(feed, with_for_update=True)
    saved = {
        (event.feed_uid or "", event.feed_occurrence or ""): event
        for event in db.scalars(select(Event).where(Event.source == "uni"))
    }
    upcoming = {key: event for key, event in saved.items() if event.starts_at > now}
    if upcoming and not any(c.starts_at > now for c in classes):
        raise FeedError("The timetable came back empty, so your saved classes were kept")

    uni = db.scalars(select(Place).where(Place.kind == "uni")).one()
    counts = {"new": 0, "changed": 0, "same": 0}
    for latest in classes:
        event = saved.get(latest.key)
        change = classify_change(_as_class(event) if event else None, latest)
        counts[change] += 1
        if change == "same":
            continue
        if event is None:
            event = Event(source="uni")
            db.add(event)
        event.feed_uid, event.feed_occurrence = latest.key
        event.title, event.location = latest.title, latest.location
        event.starts_at, event.ends_at = latest.starts_at, latest.ends_at
        event.place_id = None if latest.online else uni.id

    # Past classes often drop out of a feed. Only a missing future class means it's cancelled.
    cancelled = upcoming.keys() - {c.key for c in classes}
    for key in cancelled:
        db.delete(saved[key])

    feed.last_synced_at, feed.last_error = now, None
    feed.last_added, feed.last_changed = counts["new"], counts["changed"]
    feed.last_removed = len(cancelled)


def _as_class(event: Event) -> UniClass:
    return UniClass(
        uid=event.feed_uid or "",
        occurrence=event.feed_occurrence or "",
        title=event.title,
        location=event.location or "",
        starts_at=event.starts_at,
        ends_at=event.ends_at,
    )
