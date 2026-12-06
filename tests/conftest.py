"""Shared test fixtures."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from demo_shop.config import settings
from demo_shop.db import get_session
from demo_shop.main import app
from demo_shop.seed import seed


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
def no_active_bugs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts with all planted bugs OFF, whatever my .env says."""
    monkeypatch.setattr(settings, "active_bugs", "")
