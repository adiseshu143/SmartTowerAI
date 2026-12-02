"""Database engine and session configuration (SQLite local, Neon PostgreSQL production)."""
import logging
from typing import Any, Dict, Generator, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


logger = logging.getLogger("smarttower.db")


def normalize_database_url(raw_url: str) -> str:
    """Normalise PostgreSQL URI for SQLAlchemy + psycopg2 and preserve Neon SSL parameters."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]

    if url.startswith("sqlite"):
        return url

    parsed = urlparse(url)
    query_pairs = dict(parse_qsl(parsed.query, keep_blank_values=True))

    # psycopg2 on older Linux libpq can reject channel_binding; preserve sslmode=require for Neon
    query_pairs.pop("channel_binding", None)
    if parsed.hostname and "neon.tech" in parsed.hostname and "sslmode" not in query_pairs:
        query_pairs["sslmode"] = "require"

    rebuilt = parsed._replace(query=urlencode(query_pairs))
    return urlunparse(rebuilt)


def build_engine(raw_url: str, is_vercel: bool = False) -> Engine:
    """Create a SQLAlchemy Engine tuned for local SQLite or serverless Neon PostgreSQL."""
    normalized_url = normalize_database_url(raw_url)
    is_sqlite = normalized_url.startswith("sqlite")

    engine_kwargs: Dict[str, Any] = {"pool_pre_ping": True, "future": True}
    if is_sqlite:
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        if is_vercel:
            # Serverless functions must not hold persistent idle pool connections across invocations
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["pool_size"] = 5
            engine_kwargs["max_overflow"] = 10

    eng = create_engine(normalized_url, **engine_kwargs)
    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.close()
    return eng


_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker] = None


def get_engine() -> Engine:
    """Lazily initialize and return the SQLAlchemy Engine (never silently falls back to SQLite in prod)."""
    global _engine, _SessionLocal
    if _engine is not None:
        return _engine

    settings = get_settings()
    raw_url, source = settings.resolved_database_info
    if not raw_url:
        raise RuntimeError(
            "No PostgreSQL database URL configured for production. "
            "Connect Neon PostgreSQL (NEON_DATABASE_URL) in Vercel Storage / Environment Variables."
        )
    if (settings.is_vercel or settings.environment.lower() == "production") and raw_url.startswith("sqlite"):
        raise RuntimeError(
            f"SQLite ({source}) is disallowed in production. Configure NEON_DATABASE_URL for PostgreSQL."
        )

    _engine = build_engine(raw_url, is_vercel=settings.is_vercel)
    _SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False, class_=Session)
    logger.info("Initialized SQLAlchemy engine using %s.", source)
    return _engine


def SessionLocal() -> Session:
    """Return a new SQLAlchemy Session bound to the configured engine."""
    get_engine()
    assert _SessionLocal is not None
    return _SessionLocal()


class Base(DeclarativeBase):
    """Declarative base for all ORM entities."""


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_health() -> Dict[str, Any]:
    """Verify actual database connectivity with SELECT 1 without exposing credentials."""
    settings = get_settings()
    _raw_url, source = settings.resolved_database_info
    try:
        eng = get_engine()
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "connected": True,
            "dialect": eng.dialect.name,
            "source": source,
            "error": None,
        }
    except Exception as exc:
        return {
            "connected": False,
            "dialect": None,
            "source": source,
            "error": str(exc),
        }


def _ensure_column_migrations(target_engine: Engine) -> None:
    """Safely add newly introduced optional columns to existing tables without destructive drops."""
    inspector = inspect(target_engine)
    is_sqlite = target_engine.dialect.name == "sqlite"
    migrations = [
        ("model_runs", "artifact_blob", "BLOB" if is_sqlite else "BYTEA"),
        ("reports", "pdf_blob", "BLOB" if is_sqlite else "BYTEA"),
        ("reports", "blob_url", "VARCHAR(512)"),
    ]
    with target_engine.begin() as conn:
        for table_name, col_name, col_type in migrations:
            if inspector.has_table(table_name):
                existing = {c["name"] for c in inspector.get_columns(table_name)}
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"))


def init_db(target_engine: Optional[Engine] = None) -> None:
    """Create all tables idempotently and apply safe additive column migrations."""
    from app.models import entities  # noqa: F401

    eng = target_engine or get_engine()
    Base.metadata.create_all(bind=eng)
    _ensure_column_migrations(eng)
