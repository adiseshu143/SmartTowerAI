"""FastAPI application entry point for SmartTower AI (local & Vercel serverless compatible)."""
from contextlib import asynccontextmanager
import logging
import threading

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import routes_analytics, routes_buildings, routes_datasets, routes_ml_ops
from app.core.config import get_settings
from app.database.session import SessionLocal, check_db_health, init_db


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("smarttower")
settings = get_settings()

_init_lock = threading.Lock()
_initialized = False
_init_error: str | None = None


def ensure_initialized(seed_ml: bool = False) -> None:
    """Thread-safe one-time schema & initial building verification for ASGI & serverless cold starts."""
    global _initialized, _init_error
    if _initialized and not seed_ml:
        return
    with _init_lock:
        if not _initialized:
            try:
                from app.services.pipeline_service import ensure_default_demo_building, seed_demo_workspace_if_needed

                init_db()
                db = SessionLocal()
                try:
                    ensure_default_demo_building(db)
                    if seed_ml or not settings.is_vercel:
                        seed_demo_workspace_if_needed(db)
                    logger.info("SmartTower AI database schema verified.")
                finally:
                    db.close()
                _init_error = None
                _initialized = True
            except Exception as exc:
                _init_error = str(exc)
                logger.exception("Initialization error: %s", exc)
                raise


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        ensure_initialized(seed_ml=not settings.is_vercel)
    except Exception:
        pass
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
    if request.url.path != "/api/health" and not _initialized:
        try:
            ensure_initialized(seed_ml=False)
        except Exception as exc:
            return JSONResponse(
                status_code=503,
                content={
                    "detail": "Database initialization failed. Check NEON_DATABASE_URL and database connectivity.",
                    "error": str(exc),
                },
            )
    return await call_next(request)


@app.get("/api/health", tags=["System"])
def health_check():
    db_status = check_db_health()
    payload = {
        "status": "healthy" if db_status["connected"] else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "runtime": "vercel" if settings.is_vercel else "local",
        "database": db_status,
        "initialized": _initialized,
        "init_warning": _init_error,
    }
    if not db_status["connected"]:
        return JSONResponse(status_code=503, content=payload)
    return payload


app.include_router(routes_buildings.router, prefix="/api")
app.include_router(routes_datasets.router, prefix="/api")
app.include_router(routes_analytics.router, prefix="/api")
app.include_router(routes_ml_ops.router, prefix="/api")
