"""Plain data passed into and out of the engine. All datetimes are UTC."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import StrEnum


class EventKind(StrEnum):
    UNI = "uni"
    WORK = "work"
    ACTIVITY = "activity"


class SegmentKind(StrEnum):
    GETTING_READY = "getting_ready"
    BUFFER = "buffer"
    TRAVEL = "travel"
    EVENT = "event"
    WIND_DOWN = "wind_down"


class Location(StrEnum):
    HOME = "home"
    CAMPUS = "campus"
    WORK = "work"


class Warning(StrEnum):
    UNI_AND_WORK = "uni_and_work"
    OVERLAPPING_OUTINGS = "overlapping_outings"
    WOKE_TOO_LATE = "woke_too_late"
    PAST_BEDTIME = "past_bedtime"


@dataclass(frozen=True, order=True)
class Interval:
    """A half-open span: it includes `start` but not `end`."""

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.utcoffset() != timedelta(0) or self.end.utcoffset() != timedelta(0):
            raise ValueError("Interval times must be UTC")
        if self.end <= self.start:
            raise ValueError("Interval must end after it starts")

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


@dataclass(frozen=True)
class Event:
    title: str
    kind: EventKind
    span: Interval
    online: bool = False
    # Each way. None means the saved uni or work time, or no travel for an activity.
    travel: timedelta | None = None


@dataclass(frozen=True)
class Settings:
    getting_ready: timedelta = timedelta(minutes=60)
    default_wake: time = time(10, 0)
    default_bedtime: time = time(0, 0)
    buffer: timedelta = timedelta(minutes=15)
    wind_down: timedelta = timedelta(minutes=30)
    min_block: timedelta = timedelta(minutes=30)
    realistic_percent: int = 70
    sleep_target: timedelta = timedelta(hours=8)
    uni_travel: timedelta = timedelta(minutes=105)
    work_travel: timedelta = timedelta(minutes=60)
    # Each way, how much of the journey is usable for light work.
    uni_usable_travel: timedelta = timedelta(0)
    work_usable_travel: timedelta = timedelta(0)
    # Time a class gap must leave at home to be worth the trip. None: never go home.
    min_time_at_home: timedelta | None = None


@dataclass(frozen=True)
class DayInput:
    date: date
    events: tuple[Event, ...] = ()
    actual_wake: datetime | None = None
    bedtime: datetime | None = None


@dataclass(frozen=True)
class Segment:
    """Something that uses up time. Segments can overlap."""

    kind: SegmentKind
    span: Interval
    title: str = ""


@dataclass(frozen=True)
class FreeBlock:
    span: Interval
    location: Location


@dataclass(frozen=True)
class FreeTime:
    """Totals for a set of free blocks."""

    blocks: tuple[FreeBlock, ...]
    short_blocks: tuple[FreeBlock, ...]
    total: timedelta
    realistic: timedelta


@dataclass(frozen=True)
class DayResult:
    date: date
    wake: datetime
    wake_is_estimate: bool
    bedtime: datetime
    bedtime_is_estimate: bool
    segments: tuple[Segment, ...]
    # None when the day can't be worked out, such as uni and work together.
    free: FreeTime | None
    usable_travel: timedelta
    warnings: tuple[Warning, ...] = field(default=())
