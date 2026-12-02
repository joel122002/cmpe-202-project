from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def add_missing_columns(bind=engine) -> None:
    """Add columns introduced after a database was first created; create_all only adds new tables."""
    # shortcut: hand-written column upgrade until the team adopts Alembic migrations.
    with bind.begin() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("listings")}
        if "amenities" not in columns:
            if_not_exists = " IF NOT EXISTS" if connection.dialect.name == "postgresql" else ""
            connection.execute(text(f"ALTER TABLE listings ADD COLUMN{if_not_exists} amenities JSON"))
