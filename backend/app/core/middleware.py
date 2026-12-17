import time
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import correlation_id_ctx, logger


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """
    Extracts or generates an X-Correlation-ID header, attaches it to the contextvar,
    and returns it in the response headers.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        header_corr_id = request.headers.get("X-Correlation-ID") or request.headers.get("X-Request-ID")
        correlation_id = header_corr_id if header_corr_id else str(uuid.uuid4())
        
        token = correlation_id_ctx.set(correlation_id)
        start_time = time.perf_counter()

        try:
            response: Response = await call_next(request)
            process_time = (time.perf_counter() - start_time) * 1000
            
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Process-Time-Ms"] = f"{process_time:.2f}"
            
            # Log successful or non-health check requests
            if not request.url.path.endswith("/health"):
                logger.info(
                    f"{request.method} {request.url.path} returned {response.status_code} in {process_time:.2f}ms"
                )
            return response
        except Exception as exc:
            process_time = (time.perf_counter() - start_time) * 1000
            logger.error(
                f"Unhandled exception processing {request.method} {request.url.path}: {str(exc)}",
                exc_info=True,
            )
            raise exc
        finally:
            correlation_id_ctx.reset(token)
