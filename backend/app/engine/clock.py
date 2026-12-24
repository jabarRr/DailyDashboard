"""Conversion between London wall-clock times and UTC."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

LONDON = ZoneInfo("Europe/London")
NOON = time(12, 0)


def london_to_utc(day: date, at: time) -> datetime:
    return datetime.combine(day, at, tzinfo=LONDON).astimezone(UTC)


def bedtime_to_utc(day: date, at: time) -> datetime:
    """A bedtime before noon means the night after `day`, so 00:00 ends the day."""
    night = day + timedelta(days=1) if at < NOON else day
    return london_to_utc(night, at)
