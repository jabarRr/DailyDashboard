from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import Db
from app.schemas import PlaceIn, PlaceOut
from app.tables import Place

router = APIRouter(prefix="/places")


@router.get("", response_model=list[PlaceOut])
def list_places(db: Db) -> list[Place]:
    return list(db.scalars(select(Place).order_by(Place.kind == "other", Place.name)))


@router.post("", status_code=201, response_model=PlaceOut)
def add_place(body: PlaceIn, db: Db) -> Place:
    place = Place(**body.model_dump())
    db.add(place)
    db.commit()
    return place


@router.put("/{place_id}", response_model=PlaceOut)
def update_place(place_id: int, body: PlaceIn, db: Db) -> Place:
    place = db.get(Place, place_id)
    if not place:
        raise HTTPException(404, "Place not found")
    for key, value in body.model_dump().items():
        setattr(place, key, value)
    db.commit()
    return place


@router.delete("/{place_id}", status_code=204)
def delete_place(place_id: int, db: Db) -> None:
    place = db.get(Place, place_id)
    if not place:
        raise HTTPException(404, "Place not found")
    if place.kind != "other":
        raise HTTPException(409, "Uni and work can be edited but not deleted")
    db.delete(place)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An activity still uses this place") from None
