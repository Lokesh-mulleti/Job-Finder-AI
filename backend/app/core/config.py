import json
from pathlib import Path
from typing import Any, Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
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
    ALLOWED_ORIGINS: list[str] = [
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
            if v.startswith("["):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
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
        if isinstance(v, str) and v:
            if v.startswith("sqlite+aiosqlite:///") and "./" in v:
                db_path = Path(__file__).resolve().parent.parent.parent / "jobfinder.db"
                return f"sqlite+aiosqlite:///{db_path.as_posix()}"
            return v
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
        if isinstance(v, str) and v:
            if v.startswith("sqlite:///") and "./" in v:
                db_path = Path(__file__).resolve().parent.parent.parent / "jobfinder.db"
                return f"sqlite:///{db_path.as_posix()}"
            return v
        values = info.data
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
