"""Database connection."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_config


@lru_cache
def get_engine() -> Engine:
    # pre_ping replaces connections that Neon closed while it was asleep.
    return create_engine(get_config().database_url, pool_pre_ping=True)


def get_db() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]
