"""Pure functions that read a university calendar feed. No network or database."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal

import recurring_ical_events
from icalendar import Calendar

from app.engine.clock import LONDON

ONLINE = re.compile(r"\b(online|teams|zoom|virtual)\b", re.IGNORECASE)
Change = Literal["new", "changed", "same"]


class FeedError(Exception):
    """A problem worth showing. Its message must never contain the feed's address."""


@dataclass(frozen=True)
class UniClass:
    uid: str
    occurrence: str  # which one, for a repeating class. Empty for a class that doesn't repeat.
    title: str
    location: str
    starts_at: datetime
    ends_at: datetime

    @property
    def key(self) -> tuple[str, str]:
        return self.uid, self.occurrence

    @property
    def online(self) -> bool:
        return bool(ONLINE.search(self.location))


def parse_feed(content: bytes, first: date, last: date) -> list[UniClass]:
    """Every class between two dates, with repeats, moves and cancellations worked out."""
    try:
        calendar = Calendar.from_ical(content)
        repeating = {
            str(event.get("UID"))
            for event in calendar.walk("VEVENT")
            if any(name in event for name in ("RRULE", "RDATE", "RECURRENCE-ID"))
        }
        events = recurring_ical_events.of(calendar).between(first, last)
        classes = {}
        for event in events:
            start, end = event.start, event.end
            # All-day entries, such as a reading week, aren't classes.
            if not isinstance(start, datetime) or not isinstance(end, datetime):
                continue
            if str(event.get("STATUS", "")).upper() == "CANCELLED" or end <= start:
                continue
            uid = str(event.get("UID"))
            occurrence = _to_utc(event["RECURRENCE-ID"].dt).isoformat() if uid in repeating else ""
            found = UniClass(
                uid=uid,
                occurrence=occurrence,
                title=str(event.get("SUMMARY", "")).strip() or "Class",
                location=str(event.get("LOCATION", "")).strip(),
                starts_at=_to_utc(start),
                ends_at=_to_utc(end),
            )
            classes[found.key] = found
    except (ValueError, KeyError, TypeError, AttributeError):
        raise FeedError("That link didn't return a calendar. Copy it again from QMUL") from None
    return sorted(classes.values(), key=lambda c: c.starts_at)


def classify_change(old: UniClass | None, latest: UniClass) -> Change:
    """What a sync should do with one class. `old` is what was saved last time, if anything."""
    if old is None:
        return "new"
    return "same" if old == latest else "changed"


def _to_utc(moment: datetime) -> datetime:
    # A time with no zone means local time, which for QMUL is London.
    return (moment if moment.tzinfo else moment.replace(tzinfo=LONDON)).astimezone(UTC)
