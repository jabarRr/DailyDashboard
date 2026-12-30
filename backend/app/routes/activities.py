from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Db
from app.schedule import to_moments
from app.schemas import ActivityDetails, ActivityIn, RuleIn, RuleOut, SkipIn
from app.tables import ActivityRule, Event, Place

router = APIRouter()


def _check_place(db: Session, body: ActivityDetails) -> None:
    if body.place_id is not None and not db.get(Place, body.place_id):
        raise HTTPException(422, "That place doesn't exist")


def _get_activity(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if not event or event.source != "activity":
        raise HTTPException(404, "Activity not found")
    return event


def _get_rule(db: Session, rule_id: int) -> ActivityRule:
    rule = db.get(ActivityRule, rule_id)
    if not rule:
        raise HTTPException(404, "Activity not found")
    return rule


def _fill_activity(event: Event, body: ActivityIn) -> None:
    event.title = body.title
    event.starts_at, event.ends_at = to_moments(body.date, body.start, body.end)
    event.place_id = body.place_id
    event.travel_minutes = body.travel_minutes


@router.post("/activities", status_code=201)
def add_activity(body: ActivityIn, db: Db) -> int:
    _check_place(db, body)
    event = Event(source="activity")
    _fill_activity(event, body)
    db.add(event)
    db.commit()
    return event.id


@router.put("/activities/{event_id}", status_code=204)
def update_activity(event_id: int, body: ActivityIn, db: Db) -> None:
    _check_place(db, body)
    _fill_activity(_get_activity(db, event_id), body)
    db.commit()


@router.delete("/activities/{event_id}", status_code=204)
def delete_activity(event_id: int, db: Db) -> None:
    db.delete(_get_activity(db, event_id))
    db.commit()


@router.get("/activity-rules", response_model=list[RuleOut])
def list_rules(db: Db) -> list[ActivityRule]:
    return list(db.scalars(select(ActivityRule).order_by(ActivityRule.title)))


@router.post("/activity-rules", status_code=201)
def add_rule(body: RuleIn, db: Db) -> int:
    _check_place(db, body)
    rule = ActivityRule(**body.model_dump(exclude={"weekdays"}), weekdays=sorted(body.weekdays))
    db.add(rule)
    db.commit()
    return rule.id


@router.put("/activity-rules/{rule_id}", status_code=204)
def update_rule(rule_id: int, body: RuleIn, db: Db) -> None:
    _check_place(db, body)
    rule = _get_rule(db, rule_id)
    for key, value in body.model_dump(exclude={"weekdays"}).items():
        setattr(rule, key, value)
    rule.weekdays = sorted(body.weekdays)
    db.commit()


@router.delete("/activity-rules/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Db) -> None:
    db.delete(_get_rule(db, rule_id))
    db.commit()


@router.post("/activity-rules/{rule_id}/skip", status_code=204)
def skip_date(rule_id: int, body: SkipIn, db: Db) -> None:
    """Leaves out one date without changing the rest."""
    rule = _get_rule(db, rule_id)
    rule.skipped = sorted({*rule.skipped, body.date})
    db.commit()
