"""Database engine and session management."""

from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from demo_shop.config import settings

# The engine manages connections to the database. One per application.
# check_same_thread=False: SQLite normally forbids sharing a connection across
# threads, but FastAPI serves requests on several threads, so we allow it.
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})


def init_db() -> None:
    """Create all tables that don't exist yet."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """Give one database session per request, closed automatically afterwards."""
    with Session(engine) as session:
        yield session
