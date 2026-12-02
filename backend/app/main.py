"""FastAPI application entry point for SmartTower AI."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analytics, routes_buildings, routes_datasets, routes_ml_ops
from app.core.config import get_settings
from app.database.session import SessionLocal, init_db
from app.services.pipeline_service import seed_demo_workspace_if_needed


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("smarttower")
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_demo_workspace_if_needed(db)
        logger.info("SmartTower AI database and initial demonstration ML workspace verified.")
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "healthy", "service": settings.app_name, "version": settings.app_version}


app.include_router(routes_buildings.router, prefix="/api")
app.include_router(routes_datasets.router, prefix="/api")
app.include_router(routes_analytics.router, prefix="/api")
app.include_router(routes_ml_ops.router, prefix="/api")
