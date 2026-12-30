from datetime import date, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.db import Db
from app.engine.clock import LONDON, london_to_utc
from app.schedule import repeat_dates, resolve_shift_end
from app.schemas import ScheduleItem
from app.tables import ActivityRule, Event, Place

router = APIRouter()


@router.get("/schedule")
def get_schedule(
    db: Db, start: date, days: Annotated[int, Query(ge=1, le=62)] = 14
) -> list[ScheduleItem]:
    """Everything that starts on these days, in order."""
    end = start + timedelta(days=days)
    events = db.scalars(
        select(Event).where(
            Event.starts_at >= london_to_utc(start, time(0)),
            Event.starts_at < london_to_utc(end, time(0)),
        )
    )
    items = [_from_event(event) for event in events]
    for rule in db.scalars(select(ActivityRule)):
        last = end - timedelta(days=1)
        items += [
            _from_rule(rule, day)
            for day in repeat_dates(
                rule.weekdays, rule.starts_on, rule.ends_on, rule.skipped, start, last
            )
        ]
    return sorted(items, key=lambda item: (item.date, item.start, item.title))


def _travel(place: Place | None, override: int | None) -> int:
    if override is not None:
        return override
    return place.travel_minutes if place else 0


def _from_event(event: Event) -> ScheduleItem:
    start, end = event.starts_at.astimezone(LONDON), event.ends_at.astimezone(LONDON)
    return ScheduleItem(
        date=start.date(),
        kind=event.source,  # type: ignore[arg-type]  # the database only allows these values
        title=event.title,
        start=start.time(),
        end=end.time(),
        ends_next_day=end.date() > start.date(),
        place=event.place.name if event.place else None,
        place_id=event.place_id,
        travel_minutes=_travel(event.place, event.travel_minutes),
        travel_override=event.travel_minutes,
        location=event.location,
        event_id=event.id,
    )


def _from_rule(rule: ActivityRule, day: date) -> ScheduleItem:
    return ScheduleItem(
        date=day,
        kind=rule.kind,  # type: ignore[arg-type]  # the database only allows these values
        title=rule.title,
        start=rule.start,
        end=rule.end,
        ends_next_day=resolve_shift_end(day, rule.start, rule.end) > day,
        place=rule.place.name if rule.place else None,
        place_id=rule.place_id,
        travel_minutes=_travel(rule.place, rule.travel_minutes),
        travel_override=rule.travel_minutes,
        rule_id=rule.id,
    )
