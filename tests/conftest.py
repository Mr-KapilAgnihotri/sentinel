"""Shared test fixtures."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from demo_shop import reporter
from demo_shop.config import settings
from demo_shop.db import get_session
from demo_shop.main import app
from demo_shop.seed import seed
from sentinel.api.main import app as sentinel_app
from sentinel.core.db import get_session as sentinel_get_session


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A test client backed by a fresh in-memory database for every test."""
    # "sqlite://" with no file = in-memory DB, thrown away after the test.
    # StaticPool: all sessions share one connection, so they see the same in-memory data.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session)

    def get_test_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    # Dependency injection pays off: swap the real DB for the test DB.
    app.dependency_overrides[get_session] = get_test_session
    yield TestClient(app)
    app.dependency_overrides.clear()  # clean up so tests don't affect each other


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts with bugs OFF and reporting OFF, whatever my .env says."""
    monkeypatch.setattr(settings, "active_bugs", "")
    monkeypatch.setattr(settings, "sentinel_url", "")


@pytest.fixture
def sentinel_client() -> Iterator[TestClient]:
    """A test client for Sentinel's API, with its own in-memory database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    def get_test_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    sentinel_app.dependency_overrides[sentinel_get_session] = get_test_session
    yield TestClient(sentinel_app)
    sentinel_app.dependency_overrides.clear()


@pytest.fixture
def sent_alerts(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Switch reporting on, but capture alerts in a list instead of sending them."""
    sent: list[dict[str, Any]] = []

    async def fake_send_alert(payload: dict[str, Any]) -> bool:
        sent.append(payload)
        return True

    monkeypatch.setattr(settings, "sentinel_url", "http://sentinel.test")
    monkeypatch.setattr(reporter, "send_alert", fake_send_alert)
    return sent
