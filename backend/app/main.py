"""FastAPI application entry point for SmartTower AI (local & Vercel serverless compatible)."""
from contextlib import asynccontextmanager
import logging
import threading

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analytics, routes_buildings, routes_datasets, routes_ml_ops
from app.core.config import get_settings
from app.database.session import SessionLocal, init_db
from app.services.pipeline_service import seed_demo_workspace_if_needed


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("smarttower")
settings = get_settings()

_init_lock = threading.Lock()
_initialized = False


def ensure_initialized() -> None:
    """Thread-safe one-time schema & initial dataset verification for ASGI & serverless cold starts."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        init_db()
        db = SessionLocal()
        try:
            seed_demo_workspace_if_needed(db)
            logger.info("SmartTower AI database and baseline ML workspace verified.")
        finally:
            db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_initialized()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Commercial Building Intelligence and ML-Based Efficiency Assessment Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def cold_start_init_middleware(request: Request, call_next):
    if not _initialized:
        ensure_initialized()
    return await call_next(request)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "runtime": "vercel" if settings.is_vercel else "local",
    }


app.include_router(routes_buildings.router, prefix="/api")
app.include_router(routes_datasets.router, prefix="/api")
app.include_router(routes_analytics.router, prefix="/api")
app.include_router(routes_ml_ops.router, prefix="/api")
