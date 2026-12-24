import os
from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR / ".env"), str(BASE_DIR.parent / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "NETRATRACE"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "netratrace-tnp-hackathon-2026-dev-secret-change-me-in-prod-9f8a7b6c5d4e"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'data' / 'netratrace.db').as_posix()}"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    OLLAMA_ENABLED: bool = True
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_TIMEOUT_SECONDS: int = 12

    ALLOW_PRIVATE_TARGETS: bool = False
    WEBSITE_LIVE_FETCH_ENABLED: bool = True
    WEBSITE_FETCH_TIMEOUT_SECONDS: int = 8
    WEBSITE_MAX_REDIRECTS: int = 3
    WEBSITE_MAX_RESPONSE_BYTES: int = 1048576

    DATA_DIR: str = str(BASE_DIR / "data")
    MAX_UPLOAD_SIZE_MB: int = 10

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 240

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def data_path(self) -> Path:
        p = Path(self.DATA_DIR)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def evidence_dir(self) -> Path:
        p = self.data_path / "evidence"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def screenshots_dir(self) -> Path:
        p = self.data_path / "screenshots"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def reports_dir(self) -> Path:
        p = self.data_path / "reports"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # Ensure data directories exist
    _ = s.evidence_dir
    _ = s.screenshots_dir
    _ = s.reports_dir
    return s


settings = get_settings()
