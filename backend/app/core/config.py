"""Application configuration using Pydantic Settings with Vercel serverless compatibility."""
from functools import lru_cache
import os
from pathlib import Path
import tempfile
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BASE_DIR.parent
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
TMP_BASE = Path(tempfile.gettempdir()) / "smarttower"


def _default_database_url() -> str:
    # Support standard DATABASE_URL or Vercel Marketplace POSTGRES_URL
    env_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if env_url:
        return env_url
    if IS_VERCEL:
        TMP_BASE.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{(TMP_BASE / 'smarttower.db').as_posix()}"
    return f"sqlite:///{(ROOT_DIR / 'data' / 'smarttower.db').as_posix()}"


class Settings(BaseSettings):
    app_name: str = "SmartTower AI"
    app_version: str = "1.0.0"
    environment: str = "production" if IS_VERCEL else "development"
    debug: bool = False
    is_vercel: bool = IS_VERCEL

    database_url: str = _default_database_url()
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
