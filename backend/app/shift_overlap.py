"""Stops a shift being added on top of another one, weekly shifts included."""

from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.clock import LONDON
from app.schedule import repeat_dates, to_moments
from app.tables import ActivityRule, Event

Span = tuple[datetime, datetime]


def check_shift_overlaps(db: Session, spans: list[Span], ignore: int | None = None) -> None:
    rules = db.scalars(select(ActivityRule).where(ActivityRule.kind == "work")).all()
    for index, (start, end) in enumerate(spans):
        taken = spans[:index]
        events = db.scalars(
            select(Event).where(
                Event.source == "work", Event.starts_at < end, Event.ends_at > start
            )
        )
        taken += [(event.starts_at, event.ends_at) for event in events if event.id != ignore]
        # Start a day early, in case a weekly shift runs past midnight into this one.
        first = start.astimezone(LONDON).date() - timedelta(days=1)
        last = end.astimezone(LONDON).date()
        for rule in rules:
            days = repeat_dates(
                rule.weekdays, rule.starts_on, rule.ends_on, rule.skipped, first, last
            )
            taken += [to_moments(day, rule.start, rule.end) for day in days]
        if any(start < other_end and other_start < end for other_start, other_end in taken):
            day = start.astimezone(LONDON)
            raise HTTPException(
                409, f"You already have a shift then on {day:%a} {day.day} {day:%b}. Edit that one"
            )
