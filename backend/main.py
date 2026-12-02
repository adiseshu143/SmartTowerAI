"""Root ASGI entrypoint for Vercel Python / FastAPI runtime."""
from app.main import app

__all__ = ["app"]
