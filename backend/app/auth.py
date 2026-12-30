"""Sign-in: one passphrase, and a long-lived session for each device."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import Db
from app.tables import DeviceSession, LoginFailure

COOKIE = "session"
# Signed in until a device goes unused for this long.
SESSION_LENGTH = timedelta(days=180)
MAX_FAILURES = 10
FAILURE_WINDOW = timedelta(minutes=15)


def hash_token(token: str) -> str:
    # The token is 256 random bits, so a fast hash is enough. Passphrases need Argon2.
    return hashlib.sha256(token.encode()).hexdigest()


def passphrase_matches(passphrase: str, stored_hash: str) -> bool:
    try:
        return PasswordHasher().verify(stored_hash, passphrase)
    except (VerificationError, InvalidHashError):
        return False


def too_many_failures(db: Session) -> bool:
    db.execute(delete(LoginFailure).where(LoginFailure.at < datetime.now(UTC) - FAILURE_WINDOW))
    db.commit()
    return (db.scalar(select(func.count()).select_from(LoginFailure)) or 0) >= MAX_FAILURES


def create_session(db: Session, device_name: str) -> str:
    now = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    db.execute(delete(DeviceSession).where(DeviceSession.expires_at < now))
    db.add(
        DeviceSession(
            token_hash=hash_token(token),
            device_name=device_name,
            last_seen_at=now,
            expires_at=now + SESSION_LENGTH,
        )
    )
    db.commit()
    return token


def require_session(db: Db, session: Annotated[str | None, Cookie()] = None) -> DeviceSession:
    now = datetime.now(UTC)
    device = session and db.scalar(
        select(DeviceSession).where(
            DeviceSession.token_hash == hash_token(session), DeviceSession.expires_at > now
        )
    )
    if not device:
        raise HTTPException(401, "Please sign in")
    if now - device.last_seen_at > timedelta(days=1):
        device.last_seen_at = now
        device.expires_at = now + SESSION_LENGTH
        db.commit()
    return device


CurrentDevice = Annotated[DeviceSession, Depends(require_session)]
