"""Application configuration using Pydantic Settings with Neon PostgreSQL & Vercel support."""
from functools import lru_cache
import os
from pathlib import Path
import tempfile
from typing import List, Optional, Tuple

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BASE_DIR.parent
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
TMP_BASE = Path(tempfile.gettempdir()) / "smarttower"


def resolve_database_url_and_source(
    is_vercel: bool = IS_VERCEL,
    environment: Optional[str] = None,
) -> Tuple[Optional[str], str]:
    """Resolve database URL with Neon priority in production and SQLite locally.

    Priority when Neon/Vercel variables are set:
    1. NEON_DATABASE_URL
    2. NEON_POSTGRES_URL
    3. POSTGRES_URL
    4. DATABASE_URL

    In Vercel/production, never silently fall back to local SQLite.
    """
    env_name = (environment or os.environ.get("ENVIRONMENT") or ("production" if is_vercel else "development")).lower()
    is_prod = is_vercel or env_name == "production"

    candidates = [
        ("NEON_DATABASE_URL", os.environ.get("NEON_DATABASE_URL")),
        ("NEON_POSTGRES_URL", os.environ.get("NEON_POSTGRES_URL")),
        ("POSTGRES_URL", os.environ.get("POSTGRES_URL")),
        ("DATABASE_URL", os.environ.get("DATABASE_URL")),
    ]
    for key, val in candidates:
        if val and val.strip():
            # Reject unedited placeholder credentials in production
            if is_prod and "user:password@host" in val:
                continue
            return val.strip(), key

    if is_prod:
        return None, "missing_production_database_url"

    return f"sqlite:///{(ROOT_DIR / 'data' / 'smarttower.db').as_posix()}", "local_sqlite"


class Settings(BaseSettings):
    app_name: str = "SmartTower AI"
    app_version: str = "1.0.0"
    environment: str = "production" if IS_VERCEL else "development"
    debug: bool = False
    is_vercel: bool = IS_VERCEL

    database_url: Optional[str] = None
    neon_database_url: Optional[str] = None
    neon_postgres_url: Optional[str] = None
    neon_database_url_unpooled: Optional[str] = None
    postgres_url: Optional[str] = None

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"
    max_upload_mb: int = 4 if IS_VERCEL else 15
    secret_key: str = "smarttower-local-dev-key-change-in-production"
    rate_limit_per_minute: int = 60
    blob_read_write_token: Optional[str] = None

    model_dir: str = str(TMP_BASE / "ml_models") if IS_VERCEL else str(ROOT_DIR / "ml_models")
    data_dir: str = str(TMP_BASE / "data") if IS_VERCEL else str(ROOT_DIR / "data")
    reports_dir: str = str(TMP_BASE / "reports") if IS_VERCEL else str(ROOT_DIR / "reports")

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    @property
    def resolved_database_info(self) -> Tuple[Optional[str], str]:
        """Return (database_url, source_env_name) honoring NEON_DATABASE_URL priority."""
        is_prod = self.is_vercel or self.environment.lower() == "production"
        ordered = [
            ("NEON_DATABASE_URL", self.neon_database_url or os.environ.get("NEON_DATABASE_URL")),
            ("NEON_POSTGRES_URL", self.neon_postgres_url or os.environ.get("NEON_POSTGRES_URL")),
            ("POSTGRES_URL", self.postgres_url or os.environ.get("POSTGRES_URL")),
            ("DATABASE_URL", self.database_url or os.environ.get("DATABASE_URL")),
        ]
        for key, val in ordered:
            if val and val.strip():
                if is_prod and "user:password@host" in val:
                    continue
                return val.strip(), key
        if is_prod:
            return None, "missing_production_database_url"
        return f"sqlite:///{(ROOT_DIR / 'data' / 'smarttower.db').as_posix()}", "local_sqlite"

    @property
    def active_database_url(self) -> Optional[str]:
        return self.resolved_database_info[0]

    @property
    def active_database_source(self) -> str:
        return self.resolved_database_info[1]

    @property
    def unpooled_database_url(self) -> Optional[str]:
        """Prefer NEON_DATABASE_URL_UNPOOLED for DDL/migrations when available."""
        unpooled = self.neon_database_url_unpooled or os.environ.get("NEON_DATABASE_URL_UNPOOLED")
        if unpooled and unpooled.strip():
            return unpooled.strip()
        return self.active_database_url

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        vercel_url = os.environ.get("VERCEL_URL")
        if vercel_url:
            origins.append(f"https://{vercel_url}")
        return list(dict.fromkeys(origins))

    @property
    def model_path(self) -> Path:
        path = Path(self.model_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def data_path(self) -> Path:
        path = Path(self.data_dir)
        (path / "raw").mkdir(parents=True, exist_ok=True)
        (path / "processed").mkdir(parents=True, exist_ok=True)
        (path / "sample").mkdir(parents=True, exist_ok=True)
        return path

    @property
    def reports_path(self) -> Path:
        path = Path(self.reports_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
