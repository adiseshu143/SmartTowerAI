"""Root ASGI entrypoint for Vercel Python / FastAPI runtime."""
import os
from pathlib import Path
import sys

# Ensure backend/ is always importable regardless of Vercel's invocation cwd
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Prevent joblib/loky/BLAS from spawning unsupported multiprocessing/wmic workers in serverless
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

from app.main import app  # noqa: E402

__all__ = ["app"]
