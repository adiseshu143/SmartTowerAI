"""Root ASGI entrypoint for Vercel Python / FastAPI runtime."""
import os
from pathlib import Path
import sys
import traceback

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

try:
    from app.main import app  # noqa: E402
except Exception as exc:  # pragma: no cover - defensive cold-start diagnostics
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    err_trace = traceback.format_exc()
    print("STARTUP IMPORT ERROR:", err_trace, flush=True)
    app = FastAPI(title="SmartTower AI (Startup Diagnostic)")

    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def startup_error_fallback(full_path: str):
        return JSONResponse(
            status_code=500,
            content={"error": "Backend startup import failed", "detail": str(exc), "path": full_path},
        )

__all__ = ["app"]
