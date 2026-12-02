"""Database engine and session configuration (SQLite local, PostgreSQL production)."""
import logging
from typing import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


logger = logging.getLogger("smarttower.db")
settings = get_settings()


def _normalize_db_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


normalized_url = _normalize_db_url(settings.database_url)
is_sqlite = normalized_url.startswith("sqlite")

if settings.is_vercel and is_sqlite:
    logger.warning(
        "DATABASE_URL is not configured; falling back to ephemeral /tmp SQLite. "
        "Connect a Vercel Marketplace PostgreSQL database for durable production persistence."
    )

engine_kwargs: dict = {"pool_pre_ping": True, "future": True}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Serverless-safe connection pooling for PostgreSQL
    if settings.is_vercel:
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10

engine = create_engine(normalized_url, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)


class Base(DeclarativeBase):
    """Declarative base for all ORM entities."""


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_column_migrations() -> None:
    """Safely add newly introduced optional columns to existing tables without destructive drops."""
    inspector = inspect(engine)
    migrations = [
        ("model_runs", "artifact_blob", "BLOB" if is_sqlite else "BYTEA"),
        ("reports", "pdf_blob", "BLOB" if is_sqlite else "BYTEA"),
        ("reports", "blob_url", "VARCHAR(512)"),
    ]
    with engine.begin() as conn:
        for table_name, col_name, col_type in migrations:
            if inspector.has_table(table_name):
                existing = {c["name"] for c in inspector.get_columns(table_name)}
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"))


def init_db() -> None:
    """Create all tables if missing and apply safe additive column migrations."""
    from app.models import entities  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_column_migrations()
