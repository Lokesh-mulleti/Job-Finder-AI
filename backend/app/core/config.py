import json
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL


def _normalize_async_db_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs from cloud providers (Neon, Render, Supabase) for asyncpg."""
    if raw_url.startswith("sqlite+aiosqlite:///") and "./" in raw_url:
        db_path = Path(__file__).resolve().parent.parent.parent / "jobfinder.db"
        return f"sqlite+aiosqlite:///{db_path.as_posix()}"

    if raw_url.startswith("postgres://"):
        raw_url = "postgresql+asyncpg://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql://"):
        raw_url = "postgresql+asyncpg://" + raw_url[len("postgresql://") :]

    if raw_url.startswith("postgresql+asyncpg://"):
        parts = urlsplit(raw_url)
        query_items = []
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            lower_key = key.lower()
            if lower_key == "channel_binding":
                continue
            if lower_key == "sslmode":
                query_items.append(("ssl", "disable" if value.lower() == "disable" else "require"))
                continue
            query_items.append((key, value))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment))

    return raw_url


def _normalize_sync_db_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs for synchronous SQLAlchemy/Alembic drivers (psycopg2)."""
    if raw_url.startswith("sqlite:///") and "./" in raw_url:
        db_path = Path(__file__).resolve().parent.parent.parent / "jobfinder.db"
        return f"sqlite:///{db_path.as_posix()}"

    if raw_url.startswith("postgres://"):
        raw_url = "postgresql://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql+asyncpg://"):
        raw_url = "postgresql://" + raw_url[len("postgresql+asyncpg://") :]

    if raw_url.startswith("postgresql://"):
        parts = urlsplit(raw_url)
        query_items = [
            ("sslmode", value) if key.lower() == "ssl" else (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
        ]
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment))

    return raw_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application & Runtime
    APP_NAME: str = "JobFinder AI"
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SECRET_KEY: str = Field(
        default="local_development_super_secret_key_32_characters_long_12345",
        min_length=32,
    )

    # CORS Settings
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
    ]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            raw = v.strip()
            if not raw:
                return []
            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        return [str(i).strip() for i in parsed if str(i).strip()]
                except Exception:
                    pass
            return [i.strip().strip('"').strip("'") for i in raw.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return [str(i) for i in v]
        return []

    # Database Configuration (PostgreSQL 16 + pgvector)
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "jobfinder_user"
    POSTGRES_PASSWORD: str = "jobfinder_secure_password"
    POSTGRES_DB: str = "jobfinder_db"
    DATABASE_URL: str | None = None
    DATABASE_URL_SYNC: str | None = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_async_db_connection(cls, v: str | None, info: Any) -> str:
        if isinstance(v, str) and v.strip():
            return _normalize_async_db_url(v.strip())
        values = info.data
        user = values.get("POSTGRES_USER", "jobfinder_user")
        password = values.get("POSTGRES_PASSWORD", "jobfinder_secure_password")
        server = values.get("POSTGRES_SERVER", "localhost")
        port = values.get("POSTGRES_PORT", 5432)
        db = values.get("POSTGRES_DB", "jobfinder_db")
        return URL.create(
            "postgresql+asyncpg",
            username=user,
            password=password,
            host=server,
            port=port,
            database=db,
        ).render_as_string(hide_password=False)

    @field_validator("DATABASE_URL_SYNC", mode="before")
    @classmethod
    def assemble_sync_db_connection(cls, v: str | None, info: Any) -> str:
        if isinstance(v, str) and v.strip():
            return _normalize_sync_db_url(v.strip())
        values = info.data
        async_url = values.get("DATABASE_URL")
        if isinstance(async_url, str) and async_url.strip():
            return _normalize_sync_db_url(async_url.strip())
        user = values.get("POSTGRES_USER", "jobfinder_user")
        password = values.get("POSTGRES_PASSWORD", "jobfinder_secure_password")
        server = values.get("POSTGRES_SERVER", "localhost")
        port = values.get("POSTGRES_PORT", 5432)
        db = values.get("POSTGRES_DB", "jobfinder_db")
        return URL.create(
            "postgresql",
            username=user,
            password=password,
            host=server,
            port=port,
            database=db,
        ).render_as_string(hide_password=False)

    # Redis & Task Queue
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str | None = None
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    @model_validator(mode="after")
    def sync_celery_urls_with_redis(self) -> "Settings":
        if self.REDIS_URL != "redis://localhost:6379/0":
            if self.CELERY_BROKER_URL == "redis://localhost:6379/1":
                self.CELERY_BROKER_URL = self.REDIS_URL
            if self.CELERY_RESULT_BACKEND == "redis://localhost:6379/2":
                self.CELERY_RESULT_BACKEND = self.REDIS_URL
        return self

    # Security & Auth Tokens
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 43200  # 30 Days
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    ALGORITHM: str = "HS256"

    # AI & LLM Provider Configuration
    LLM_PROVIDER: Literal["openai", "gemini", "anthropic", "ollama"] = "ollama"
    LLM_MODEL: str = "qwen2.5:1.5b"
    LLM_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    LLM_TEMPERATURE: float = 0.2
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # Embedding Model
    EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # File Storage
    STORAGE_PROVIDER: Literal["local", "s3"] = "local"
    STORAGE_LOCAL_DIR: str = "./storage/resumes"


settings = Settings()
