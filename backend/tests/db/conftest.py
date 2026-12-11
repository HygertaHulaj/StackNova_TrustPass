"""Tests against a real PostgreSQL test database (default trustpass_test, migrated to head by the fixture).

Skipped — never passed — when the database is unreachable. Set TEST_DATABASE_URL to override.
"""

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import get_db
from app.main import app
from app.modules.auth.router import throttle
from app.modules.passports.clients import get_chain, get_registry
from app.scripts.seed import seed
from tests.unit.fakes import FakeChain, FakeRegistry

TEST_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://trustpass:trustpass_dev_only@127.0.0.1:5432/trustpass_test"
)
PASSWORD = "test-only-password-42"  # noqa: S105  # synthetic test value, test DB only
TABLES = (
    "evidence_documents, passport_versions, publication_jobs, passports, lifecycle_events, audit_logs, "
    "product_translations, product_materials, products, memberships, users, organizations"
)


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    eng = create_engine(TEST_URL, pool_pre_ping=True, connect_args={"connect_timeout": 3})
    try:
        with eng.connect() as c:
            c.execute(text("select 1"))
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"test database unreachable: {type(e).__name__}")
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.set_main_option("script_location", "migrations")
    os.environ["DATABASE_URL"] = TEST_URL
    from app.core.config import get_settings

    get_settings.cache_clear()
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture()
def sm(engine: Engine) -> Iterator[sessionmaker[Session]]:
    with engine.begin() as c:
        c.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    maker = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with maker() as db:
        seed(db, PASSWORD)
    throttle._failures.clear()

    def _get_db() -> Iterator[Session]:
        with maker() as db:
            yield db

    app.dependency_overrides[get_db] = _get_db
    yield maker
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture()
def anon(sm: sessionmaker[Session]) -> TestClient:
    return TestClient(app)


def login(client: TestClient, who: str) -> TestClient:
    r = client.post("/api/v1/auth/login", json={"email": f"{who}@demo-furniture.example", "password": PASSWORD})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture()
def owner(sm: sessionmaker[Session]) -> TestClient:
    return login(TestClient(app), "owner")


@pytest.fixture()
def editor(sm: sessionmaker[Session]) -> TestClient:
    return login(TestClient(app), "editor")


@pytest.fixture()
def viewer(sm: sessionmaker[Session]) -> TestClient:
    return login(TestClient(app), "viewer")


@pytest.fixture()
def owner2(sm: sessionmaker[Session]) -> TestClient:
    return login(TestClient(app), "owner2")


@pytest.fixture()
def fakes(sm: sessionmaker[Session]) -> Iterator[tuple[FakeRegistry, FakeChain]]:
    """In-memory Registry + chain (tests/unit/fakes.py) wired into the API."""
    chain = FakeChain()
    registry = FakeRegistry(chain)
    app.dependency_overrides[get_chain] = lambda: chain
    app.dependency_overrides[get_registry] = lambda: registry
    yield registry, chain
    app.dependency_overrides.pop(get_chain, None)
    app.dependency_overrides.pop(get_registry, None)
