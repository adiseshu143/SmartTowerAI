"""Application configuration using Pydantic Settings."""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BASE_DIR.parent


class Settings(BaseSettings):
    app_name: str = "SmartTower AI"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    database_url: str = f"sqlite:///{(ROOT_DIR / 'data' / 'smarttower.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    max_upload_mb: int = 15
    secret_key: str = "smarttower-local-dev-key-change-in-production"
    rate_limit_per_minute: int = 60

    model_dir: str = str(ROOT_DIR / "ml_models")
    data_dir: str = str(ROOT_DIR / "data")
    reports_dir: str = str(ROOT_DIR / "reports")

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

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
