"""Short ways to build London times and events in tests."""

from datetime import date, datetime, time, timedelta

from app.engine.clock import LONDON, london_to_utc
from app.engine.models import Event, EventKind, FreeBlock, Interval

DAY = date(2027, 1, 13)


def at(clock: str, day: date = DAY) -> datetime:
    """A London time as UTC. "24:30" means 00:30 the next day."""
    hours, minutes = map(int, clock.split(":"))
    return london_to_utc(day + timedelta(days=hours // 24), time(hours % 24, minutes))


def span(start: str, end: str, day: date = DAY) -> Interval:
    return Interval(at(start, day), at(end, day))


def event(
    kind: EventKind,
    start: str,
    end: str,
    *,
    day: date = DAY,
    online: bool = False,
    travel: int | None = None,
) -> Event:
    each_way = None if travel is None else timedelta(minutes=travel)
    return Event(kind.value, kind, span(start, end, day), online, each_way)


def shown(blocks: tuple[FreeBlock, ...]) -> list[str]:
    """Blocks as readable London times, such as "12:00-14:00 campus"."""
    return [
        f"{b.span.start.astimezone(LONDON):%H:%M}-{b.span.end.astimezone(LONDON):%H:%M} "
        f"{b.location.value}"
        for b in blocks
    ]


def hm(hours: int, minutes: int = 0) -> timedelta:
    return timedelta(hours=hours, minutes=minutes)
