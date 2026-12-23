"""CallShield India FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import auth, call_history, complaints, dashboard, numbers, patterns, reports
from app.security import rate_limiter
from app.services.demo_seed import seed_demo_data_if_empty

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("callshield")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    Base.metadata.create_all(bind=engine)
    if settings.SEED_DEMO_DATA:
        with SessionLocal() as db:
            seed_demo_data_if_empty(db)
    logger.info("CallShield India API initialized (env=%s)", settings.APP_ENV)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Privacy-first, community-powered, defensive anti-spam calling intelligence API for India. "
        "Supports Indian phone number normalization, explainable pattern analysis, private call logs, "
        "and TRAI/operator UCC complaint generation."
    ),
    lifespan=lifespan,
)

# Strict CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Skip rate limiting for health check
    if request.url.path != "/health":
        client_ip = request.client.host if request.client else "unknown"
        allowed, remaining, retry_after = rate_limiter.check(
            f"global:{client_ip}",
            limit=settings.RATE_LIMIT_REQUESTS_PER_MINUTE,
            window_seconds=60,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": f"Too many requests. Please retry after {retry_after} seconds."},
                headers={"Retry-After": str(retry_after)},
            )
    else:
        remaining = settings.RATE_LIMIT_REQUESTS_PER_MINUTE

    response = await call_next(request)

    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    # Privacy-conscious logging: log only method, path (without query params), and status code
    logger.info("%s %s -> %s", request.method, request.url.path, response.status_code)
    return response


@app.get("/health", tags=["System"])
def health_check():
    """Health-check endpoint for Render, Docker, and uptime monitors."""
    db_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    status_code = 200 if db_ok else 503
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ok" if db_ok else "degraded",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "database": "connected" if db_ok else "error",
        },
    )


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(numbers.router)
app.include_router(reports.router)
app.include_router(patterns.router)
app.include_router(call_history.router)
app.include_router(complaints.router)
