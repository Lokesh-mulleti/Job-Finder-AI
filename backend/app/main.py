from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from app import __version__
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger, setup_logging
from app.core.middleware import CorrelationIdMiddleware
from app.core.rate_limit import RateLimitAndSecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifecycle management (startup and graceful shutdown).
    """
    setup_logging(debug=settings.DEBUG)
    logger.info(
        f"Starting {settings.APP_NAME} v{__version__} in [{settings.APP_ENV}] mode..."
    )

    # Production fail-closed security check
    if settings.APP_ENV == "production" and (
        "local_development" in settings.SECRET_KEY or len(settings.SECRET_KEY) < 32
    ):
        raise RuntimeError(
            "Unsafe default SECRET_KEY detected in production! Set a unique 32+ character SECRET_KEY."
        )

    import importlib
    importlib.import_module("app.models")
    from sqlalchemy import text
    from app.db.session import engine
    from app.models.base import Base
    try:
        async with engine.begin() as conn:
            if conn.dialect.name == "postgresql":
                await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
                await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schema verified and initialized.")
    except Exception as exc:
        logger.warning(f"Database schema auto-creation notice: {exc}")

    yield

    logger.info(f"Shutting down {settings.APP_NAME}...")


def create_application() -> FastAPI:
    """
    Application factory pattern constructing and configuring the FastAPI instance.
    """
    is_prod = settings.APP_ENV == "production"
    app = FastAPI(
        title=settings.APP_NAME,
        version=__version__,
        description="Production-level AI-powered Job Finder and Career Discovery Platform API",
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if (settings.DEBUG and not is_prod) else None,
        docs_url=f"{settings.API_V1_STR}/docs" if (settings.DEBUG and not is_prod) else None,
        redoc_url=f"{settings.API_V1_STR}/redoc" if (settings.DEBUG and not is_prod) else None,
        lifespan=lifespan,
    )

    # 1. Middlewares (outermost executes first)
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(RateLimitAndSecurityHeadersMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_origin_regex=None if is_prod else r"^https?://(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID", "X-Request-ID"],
        expose_headers=["X-Correlation-ID", "X-Process-Time-Ms"],
    )

    # 2. Global Exception Handlers
    register_exception_handlers(app)

    # 3. Root Liveness Probe
    @app.get(
        "/health",
        tags=["Health & System"],
        status_code=status.HTTP_200_OK,
        summary="Basic Liveness Probe",
    )
    async def liveness_check() -> dict[str, Any]:
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": __version__,
            "environment": settings.APP_ENV,
        }

    # 4. API v1 Master Router
    app.include_router(api_router, prefix=settings.API_V1_STR)

    return app


app = create_application()
