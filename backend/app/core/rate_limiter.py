"""
Rate limiter — prevents API spam using Redis.
Tracks per-user, per-endpoint call counts.
Includes global middleware + per-endpoint helpers.
"""
import time
import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.cache import redis_client

logger = logging.getLogger(__name__)

# Defaults
DEFAULT_MAX_CALLS = 60   # per minute
DEFAULT_WINDOW = 60      # seconds

ANALYSIS_MAX_CALLS = 20  # max 20 analysis triggers per hour
ANALYSIS_WINDOW = 3600

# Stricter limits for sensitive endpoints (per IP)
AUTH_MAX_CALLS = 10      # 10 login/register attempts per minute
AUTH_WINDOW = 60

# Sensitive path prefixes that get stricter limits
_STRICT_PATHS: dict[str, tuple[int, int]] = {
    "/api/v1/auth/login": (AUTH_MAX_CALLS, AUTH_WINDOW),
    "/api/v1/auth/register": (AUTH_MAX_CALLS, AUTH_WINDOW),
    "/api/v1/agents": (20, 60),
}


def _get_client_ip(request: Request) -> str:
    """Extract real client IP, respecting X-Forwarded-For behind reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _match_strict_path(path: str) -> tuple[int, int] | None:
    for prefix, limits in _STRICT_PATHS.items():
        if path.startswith(prefix):
            return limits
    return None


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Global rate limit middleware.
    - Default: 60 req/min per IP for all endpoints
    - Stricter: 10 req/min for auth endpoints, 20 req/min for agents
    """

    async def dispatch(self, request: Request, call_next):
        # Skip health check
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = _get_client_ip(request)
        path = request.url.path

        # Check stricter limit first
        strict = _match_strict_path(path)
        if strict:
            max_calls, window = strict
            allowed = await check_rate_limit(f"ip:{client_ip}:{path}", max_calls, window)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Quá nhiều request. Vui lòng thử lại sau."},
                    headers={"Retry-After": str(window)},
                )

        # Global per-IP limit
        allowed = await check_rate_limit(f"ip:{client_ip}", DEFAULT_MAX_CALLS, DEFAULT_WINDOW)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Quá nhiều request. Vui lòng thử lại sau."},
                headers={"Retry-After": str(DEFAULT_WINDOW)},
            )

        return await call_next(request)


async def check_rate_limit(
    key: str,
    max_calls: int = DEFAULT_MAX_CALLS,
    window: int = DEFAULT_WINDOW,
) -> bool:
    """
    Check if rate limit exceeded. Returns True if OK, False if exceeded.
    Uses Redis sliding window counter.
    """
    try:
        client = redis_client.client
        now = int(time.time())
        redis_key = f"ratelimit:{key}:{now // window}"

        count = await client.incr(redis_key)
        if count == 1:
            await client.expire(redis_key, window)

        if count > max_calls:
            logger.warning(f"Rate limit exceeded: {key} ({count}/{max_calls} in {window}s)")
            return False

        return True
    except Exception as e:
        logger.warning(f"Rate limiter error (allowing): {e}")
        return True  # Fail open — don't block if Redis is down


async def check_analysis_rate(user_id: str) -> bool:
    """Check analysis-specific rate limit (20/hour)."""
    return await check_rate_limit(
        f"analysis:{user_id}",
        max_calls=ANALYSIS_MAX_CALLS,
        window=ANALYSIS_WINDOW,
    )
