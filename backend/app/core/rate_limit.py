import time
from collections import defaultdict, deque
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from app.core.config import settings
from app.core.logging import correlation_id_ctx


class RateLimitAndSecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Production middleware enforcing:
    1. Standard HTTP security response headers on all responses.
    2. Sliding-window rate limiting on authentication and AI endpoints.
    """

    def __init__(self, app) -> None:
        super().__init__(app)
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _get_rule(self, path: str, method: str) -> tuple[int, int] | None:
        if settings.APP_ENV == "test":
            return None
        if path.endswith("/auth/login") or path.endswith("/auth/register"):
            return (25, 60)  # 25 attempts per minute per IP
        if "/ai/" in path and method == "POST":
            return (40, 60)  # 40 AI calls per minute per IP
        if path.endswith("/jobs/sync-live-portals") and method == "POST":
            return (10, 60)  # 10 live portal syncs per minute per IP
        return None

    def _is_allowed(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.monotonic()
        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            return False
        bucket.append(now)
        return True

    async def dispatch(self, request: Request, call_next) -> Response:
        rule = self._get_rule(request.url.path, request.method)
        if rule is not None:
            max_req, window = rule
            client_ip = request.client.host if request.client else "unknown"
            bucket_key = f"{client_ip}:{request.url.path}"
            if not self._is_allowed(bucket_key, max_req, window):
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "RATE_LIMIT_EXCEEDED",
                            "message": "Too many requests. Please wait a moment and try again.",
                            "details": {"retry_after_seconds": window},
                            "correlation_id": correlation_id_ctx.get(),
                        }
                    },
                    headers={"Retry-After": str(window)},
                )

        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("X-XSS-Protection", "1; mode=block")
        return response
