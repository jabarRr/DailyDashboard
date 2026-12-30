from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.auth import (
    COOKIE,
    CurrentDevice,
    create_session,
    passphrase_matches,
    too_many_failures,
)
from app.config import get_config
from app.db import Db
from app.schemas import DeviceOut, LoginIn
from app.tables import DeviceSession, LoginFailure

public = APIRouter()
router = APIRouter()


@public.post("/login", status_code=204)
def login(body: LoginIn, response: Response, db: Db) -> None:
    config = get_config()
    if not config.app_passphrase_hash:
        raise HTTPException(503, "No passphrase is set up. Run npm run passphrase")
    if too_many_failures(db):
        raise HTTPException(429, "Too many wrong attempts. Try again in 15 minutes")
    if not passphrase_matches(body.passphrase, config.app_passphrase_hash):
        db.add(LoginFailure(at=datetime.now(UTC)))
        db.commit()
        raise HTTPException(401, "Wrong passphrase")
    response.set_cookie(
        COOKIE,
        create_session(db, body.device_name),
        max_age=400 * 24 * 60 * 60,  # the longest browsers allow; the server decides expiry
        httponly=True,
        secure=config.secure_cookies,
        samesite="lax",
    )


@router.post("/logout", status_code=204)
def logout(device: CurrentDevice, response: Response, db: Db) -> None:
    db.delete(device)
    db.commit()
    response.delete_cookie(COOKIE)


@router.get("/devices")
def list_devices(device: CurrentDevice, db: Db) -> list[DeviceOut]:
    rows = db.scalars(
        select(DeviceSession)
        .where(DeviceSession.expires_at > datetime.now(UTC))
        .order_by(DeviceSession.last_seen_at.desc())
    )
    return [
        DeviceOut(
            id=row.id,
            device_name=row.device_name,
            last_seen_at=row.last_seen_at,
            current=row.id == device.id,
        )
        for row in rows
    ]


@router.delete("/devices/{device_id}", status_code=204)
def sign_out_device(device_id: int, db: Db) -> None:
    row = db.get(DeviceSession, device_id)
    if row:
        db.delete(row)
        db.commit()
