from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Db
from app.schedule import to_moments
from app.schemas import ShiftIn, ShiftsIn
from app.shift_overlap import check_shift_overlaps
from app.tables import Event, Place

router = APIRouter(prefix="/shifts")


def _save(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "You already have a shift starting at that time") from None


@router.post("", status_code=201)
def add_shifts(body: ShiftsIn, db: Db) -> int:
    """Adds every shift or none of them. Returns how many were added."""
    work = db.scalars(select(Place).where(Place.kind == "work")).one()
    spans = [to_moments(shift.date, shift.start, shift.end) for shift in body.shifts]
    check_shift_overlaps(db, spans)
    for starts_at, ends_at in spans:
        db.add(
            Event(
                source="work", title="Shift", starts_at=starts_at, ends_at=ends_at, place_id=work.id
            )
        )
    _save(db)
    return len(body.shifts)


@router.put("/{event_id}", status_code=204)
def update_shift(event_id: int, body: ShiftIn, db: Db) -> None:
    shift = db.get(Event, event_id)
    if not shift or shift.source != "work":
        raise HTTPException(404, "Shift not found")
    span = to_moments(body.date, body.start, body.end)
    check_shift_overlaps(db, [span], ignore=event_id)
    shift.starts_at, shift.ends_at = span
    _save(db)


@router.delete("/{event_id}", status_code=204)
def delete_shift(event_id: int, db: Db) -> None:
    shift = db.get(Event, event_id)
    if not shift or shift.source != "work":
        raise HTTPException(404, "Shift not found")
    db.delete(shift)
    db.commit()
