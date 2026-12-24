"""The free time calculation for one day."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.engine.clock import bedtime_to_utc, london_to_utc
from app.engine.intervals import merge_intervals
from app.engine.models import (
    DayInput,
    DayResult,
    Event,
    EventKind,
    FreeBlock,
    FreeTime,
    Interval,
    Location,
    Segment,
    SegmentKind,
    Settings,
    Warning,
)

ZERO = timedelta(0)
AWAY = {EventKind.UNI: Location.CAMPUS, EventKind.WORK: Location.WORK}


@dataclass(frozen=True)
class Outing:
    """One round trip from home."""

    kind: EventKind
    stay: Interval  # from the first event's start to the last one's end
    travel_out: timedelta
    travel_back: timedelta
    buffer: timedelta

    @property
    def span(self) -> Interval:
        """The whole time it uses, including travel and buffers."""
        return Interval(
            self.stay.start - self.travel_out - self.buffer,
            self.stay.end + self.travel_back + self.buffer,
        )

    def segments(self) -> list[Segment]:
        leave = self.stay.start - self.travel_out
        back = self.stay.end + self.travel_back
        parts = [
            (SegmentKind.BUFFER, self.span.start, leave),
            (SegmentKind.TRAVEL, leave, self.stay.start),
            (SegmentKind.TRAVEL, self.stay.end, back),
            (SegmentKind.BUFFER, back, self.span.end),
        ]
        return [Segment(kind, Interval(start, end)) for kind, start, end in parts if start < end]


def calculate_day(day: DayInput, settings: Settings) -> DayResult:
    conflict = _has_uni_and_work(day.events, settings)
    outings = [] if conflict else _build_outings(day.events, settings)
    # Everything that has to happen, apart from getting ready and winding down.
    commitments = [e.span for e in day.events] + [o.span for o in outings]

    wake = day.actual_wake or _estimate_wake(day, commitments, settings)
    bedtime, wind_down = _choose_bedtime(day, commitments, settings)

    segments = [Segment(SegmentKind.EVENT, e.span, e.title) for e in day.events]
    for outing in outings:
        segments += outing.segments()
    if settings.getting_ready:
        ready = Interval(wake, wake + settings.getting_ready)
        segments.append(Segment(SegmentKind.GETTING_READY, ready))
    if wind_down:
        segments.append(Segment(SegmentKind.WIND_DOWN, wind_down))
    segments = _clip_segments(segments, wake, bedtime)

    if conflict:
        free = None
        warnings = [Warning.UNI_AND_WORK]
    else:
        gaps = _find_gaps(wake, bedtime, [s.span for s in segments])
        free = _summarise([FreeBlock(gap, _locate(gap, outings)) for gap in gaps], settings)
        warnings = _find_warnings(wake, bedtime, commitments, outings, settings)

    return DayResult(
        date=day.date,
        wake=wake,
        wake_is_estimate=day.actual_wake is None,
        bedtime=bedtime,
        bedtime_is_estimate=day.bedtime is None,
        segments=tuple(segments),
        free=free,
        usable_travel=sum((_usable_travel(o, settings) for o in outings), ZERO),
        warnings=tuple(warnings),
    )


def free_time_from(free: FreeTime, now: datetime, settings: Settings) -> FreeTime:
    """What is left of a day's free time from `now` on."""
    left = [
        FreeBlock(Interval(max(block.span.start, now), block.span.end), block.location)
        for block in (*free.blocks, *free.short_blocks)
        if block.span.end > now
    ]
    return _summarise(sorted(left, key=lambda block: block.span), settings)


def sleep_shortfall(
    bedtime: datetime, next_wake: datetime, settings: Settings
) -> timedelta | None:
    """How far a night falls short of the sleep target, or None if it doesn't."""
    missing = settings.sleep_target - (next_wake - bedtime)
    return missing if missing > ZERO else None


def _travel_each_way(event: Event, settings: Settings) -> timedelta:
    if event.online:
        return ZERO
    if event.travel is not None:
        return event.travel
    if event.kind == EventKind.UNI:
        return settings.uni_travel
    if event.kind == EventKind.WORK:
        return settings.work_travel
    return ZERO


def _has_uni_and_work(events: Iterable[Event], settings: Settings) -> bool:
    kinds = {e.kind for e in events if _travel_each_way(e, settings)}
    return {EventKind.UNI, EventKind.WORK} <= kinds


def _build_outings(events: Iterable[Event], settings: Settings) -> list[Outing]:
    away = sorted((e for e in events if _travel_each_way(e, settings)), key=lambda e: e.span)
    main = [e for e in away if e.kind != EventKind.ACTIVITY]
    outings = [_make_outing(trip, settings) for trip in _split_into_trips(main, settings)]
    stays = [o.stay for o in outings]

    for activity in (e for e in away if e.kind == EventKind.ACTIVITY):
        # Going out from campus or work isn't leaving home, so it needs no buffer.
        from_home = not any(_contains(stay, activity.span) for stay in stays)
        outings.append(_make_outing([activity], settings, settings.buffer if from_home else ZERO))
    return outings


def _split_into_trips(events: list[Event], settings: Settings) -> list[list[Event]]:
    """Group sorted uni or work events, starting a new trip where going home is worth it."""
    trips: list[list[Event]] = []
    for event in events:
        if trips and not _worth_going_home(trips[-1], event, settings):
            trips[-1].append(event)
        else:
            trips.append([event])
    return trips


def _worth_going_home(trip: list[Event], following: Event, settings: Settings) -> bool:
    if settings.min_time_at_home is None:
        return False
    last = max(trip, key=lambda e: e.span.end)
    travel = _travel_each_way(last, settings) + _travel_each_way(following, settings)
    at_home = following.span.start - last.span.end - travel - 2 * settings.buffer
    return at_home >= settings.min_time_at_home


def _make_outing(
    trip: list[Event], settings: Settings, buffer: timedelta | None = None
) -> Outing:
    last = max(trip, key=lambda e: e.span.end)
    return Outing(
        kind=trip[0].kind,
        stay=Interval(trip[0].span.start, last.span.end),
        travel_out=_travel_each_way(trip[0], settings),
        travel_back=_travel_each_way(last, settings),
        buffer=settings.buffer if buffer is None else buffer,
    )


def _estimate_wake(day: DayInput, commitments: list[Interval], settings: Settings) -> datetime:
    """Early enough for the first commitment, and never later than the default."""
    default = london_to_utc(day.date, settings.default_wake)
    return min([default, *(c.start - settings.getting_ready for c in commitments)])


def _choose_bedtime(
    day: DayInput, commitments: list[Interval], settings: Settings
) -> tuple[datetime, Interval | None]:
    """The bedtime, plus time to wind down if a late finish pushed it back."""
    if day.bedtime:
        return day.bedtime, None
    default = bedtime_to_utc(day.date, settings.default_bedtime)
    last_end = max((c.end for c in commitments), default=default - settings.wind_down)
    bedtime = last_end + settings.wind_down
    if bedtime <= default:
        return default, None
    return bedtime, Interval(last_end, bedtime) if settings.wind_down else None


def _clip_segments(segments: list[Segment], start: datetime, end: datetime) -> list[Segment]:
    clipped = [
        Segment(s.kind, Interval(max(s.span.start, start), min(s.span.end, end)), s.title)
        for s in segments
        if s.span.start < end and s.span.end > start and start < end
    ]
    return sorted(clipped, key=lambda s: s.span)


def _find_gaps(start: datetime, end: datetime, busy: list[Interval]) -> list[Interval]:
    gaps = []
    cursor = start
    for used in merge_intervals(busy):
        if used.start > cursor:
            gaps.append(Interval(cursor, used.start))
        cursor = used.end
    if cursor < end:
        gaps.append(Interval(cursor, end))
    return gaps


def _locate(gap: Interval, outings: list[Outing]) -> Location:
    for outing in outings:
        if outing.kind in AWAY and _contains(outing.stay, gap):
            return AWAY[outing.kind]
    return Location.HOME


def _summarise(blocks: list[FreeBlock], settings: Settings) -> FreeTime:
    long = tuple(b for b in blocks if b.span.duration >= settings.min_block)
    short = tuple(b for b in blocks if b.span.duration < settings.min_block)
    workable = sum((b.span.duration for b in long), ZERO)
    return FreeTime(
        blocks=long,
        short_blocks=short,
        total=sum((b.span.duration for b in blocks), ZERO),
        realistic=workable * settings.realistic_percent // 100,
    )


def _usable_travel(outing: Outing, settings: Settings) -> timedelta:
    usable = {
        EventKind.UNI: settings.uni_usable_travel,
        EventKind.WORK: settings.work_usable_travel,
    }.get(outing.kind, ZERO)
    return min(usable, outing.travel_out) + min(usable, outing.travel_back)


def _find_warnings(
    wake: datetime,
    bedtime: datetime,
    commitments: list[Interval],
    outings: list[Outing],
    settings: Settings,
) -> list[Warning]:
    warnings = []
    if _outings_clash(outings):
        warnings.append(Warning.OVERLAPPING_OUTINGS)
    if any(wake + settings.getting_ready > c.start for c in commitments):
        warnings.append(Warning.WOKE_TOO_LATE)
    if any(c.end > bedtime for c in commitments):
        warnings.append(Warning.PAST_BEDTIME)
    return warnings


def _outings_clash(outings: list[Outing]) -> bool:
    """True if two trips overlap, unless one fits inside the other's stay."""
    return any(
        a.span.start < b.span.end
        and b.span.start < a.span.end
        and not _contains(a.stay, b.span)
        and not _contains(b.stay, a.span)
        for i, a in enumerate(outings)
        for b in outings[i + 1 :]
    )


def _contains(outer: Interval, inner: Interval) -> bool:
    return outer.start <= inner.start and inner.end <= outer.end
