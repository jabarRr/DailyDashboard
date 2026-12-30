import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:local-only@127.0.0.1:5433/dashboard_test"
)
# Set before the app loads its config. Tests empty the tables, so never use a real database.
assert TEST_DATABASE_URL.endswith("/dashboard_test")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["DATABASE_URL_UNPOOLED"] = TEST_DATABASE_URL

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config as AlembicConfig  # noqa: E402
from argon2 import PasswordHasher  # noqa: E402
from cryptography.fernet import Fernet  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import get_config  # noqa: E402
from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402

PASSPHRASE = "correct horse battery staple"


@pytest.fixture(scope="session")
def migrated() -> AlembicConfig:
    alembic = AlembicConfig(Path(__file__).parents[1] / "alembic.ini")
    command.upgrade(alembic, "head")
    # A cheap hash keeps the tests fast.
    cheap = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    get_config().app_passphrase_hash = cheap.hash(PASSPHRASE)
    get_config().feed_key = Fernet.generate_key().decode()
    return alembic


@pytest.fixture
def anonymous(migrated: AlembicConfig) -> Iterator[TestClient]:
    with get_engine().begin() as db:
        db.execute(text("TRUNCATE events, activity_rules, sessions, login_failures, calendar_feed"))
        db.execute(text("DELETE FROM places WHERE kind = 'other'"))
        db.execute(text("UPDATE places SET travel_minutes = 60 WHERE kind = 'work'"))
    # https, because the session cookie is only sent over secure connections.
    with TestClient(app, base_url="https://testserver") as client:
        yield client


@pytest.fixture
def client(anonymous: TestClient) -> TestClient:
    body = {"passphrase": PASSPHRASE, "device_name": "Test"}
    assert anonymous.post("/api/login", json=body).status_code == 204
    return anonymous
