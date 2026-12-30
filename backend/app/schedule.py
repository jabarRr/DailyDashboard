"""Pure functions that turn entered dates and times into real moments."""

from collections.abc import Collection
from datetime import date, datetime, time, timedelta

from app.engine.clock import london_to_utc


def resolve_shift_end(day: date, start: time, end: time) -> date:
    """The date something ends on, given the day it starts.

    16:00 to 22:00 ends the same day.
    18:00 to 02:00 ends the next day.
    18:00 to 00:00 also ends the next day.

    `start` and `end` are never equal: the API rejects that first.
    """
    # Yours to write. tests/test_schedule.py describes what it must do.
    raise NotImplementedError("resolve_shift_end is waiting for you")


def to_moments(day: date, start: time, end: time) -> tuple[datetime, datetime]:
    """London times on `day` as UTC start and end moments."""
    return london_to_utc(day, start), london_to_utc(resolve_shift_end(day, start, end), end)


def repeat_dates(
    weekdays: Collection[int],
    starts_on: date,
    ends_on: date | None,
    skipped: Collection[date],
    first: date,
    last: date,
) -> list[date]:
    """The dates a weekly activity falls on from `first` to `last`, both included."""
    first = max(first, starts_on)
    last = min(last, ends_on) if ends_on else last
    days = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return [day for day in days if day.weekday() in weekdays and day not in skipped]
