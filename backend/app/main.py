import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import v1_router
from app.config import settings
from app.core.cache import redis_client
from app.core.rate_limiter import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.storage import minio_client

# Configure logging: show pipeline/agent logs, suppress SQL noise
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stderr,
    force=True,
)
# Suppress noisy SQL logs
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_client.connect()
    minio_client.ensure_bucket()
    # Reset stuck "analyzing" tenders (pipeline threads died on previous restart)
    await _reset_stuck_tenders()
    yield
    await redis_client.disconnect()


async def _reset_stuck_tenders():
    """Reset tenders stuck in ANALYZING status back to OPEN on startup."""
    try:
        from app.core.database import async_session_factory
        from sqlalchemy import text
        async with async_session_factory() as session:
            result = await session.execute(text(
                "UPDATE tenders SET status = 'OPEN', updated_at = now() "
                "WHERE UPPER(status) = 'ANALYZING' "
                "RETURNING id"
            ))
            stuck = result.fetchall()
            if stuck:
                await session.commit()
                logger.warning(f"[startup] Reset {len(stuck)} stuck ANALYZING tenders to OPEN")
            else:
                logger.info("[startup] No stuck tenders")
    except Exception as e:
        logger.warning(f"[startup] Failed to reset stuck tenders: {e}")


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers — outermost, always applied
app.add_middleware(SecurityHeadersMiddleware)

# Rate limiting — must be added after CORS so CORS headers are present on 429 responses
app.add_middleware(RateLimitMiddleware)

app.include_router(v1_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
