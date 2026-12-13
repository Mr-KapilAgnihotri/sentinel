"""Database engine and session management for Sentinel."""

from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from sentinel.core.config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})


def init_db() -> None:
    """Create all tables that don't exist yet."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """One database session per request, closed automatically afterwards."""
    with Session(engine) as session:
        yield session
