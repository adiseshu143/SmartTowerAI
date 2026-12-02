"""Security utilities: path safety, CSV sanitization, password hashing, and rate limiting."""
import hashlib
import hmac
import os
import re
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_filename(filename: str, expected_ext: str | None = None) -> str:
    """Return a UUID-prefixed safe filename without directory components."""
    base = Path(filename or "upload").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._") or "file"
    if expected_ext:
        ext = expected_ext if expected_ext.startswith(".") else f".{expected_ext}"
        if not cleaned.lower().endswith(ext.lower()):
            cleaned = f"{Path(cleaned).stem}{ext}"
    return f"{uuid.uuid4().hex[:12]}_{cleaned[:80]}"


def resolve_safe_path(base_dir: Path, target_name: str) -> Path:
    """Prevent directory traversal by verifying resolved path stays inside base_dir."""
    base_resolved = base_dir.resolve()
    candidate = (base_resolved / Path(target_name).name).resolve()
    if base_resolved not in candidate.parents and candidate != base_resolved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path requested.",
        )
    return candidate


def sanitize_csv_cell(value: object) -> object:
    """Mitigate CSV formula injection when exporting strings."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return f"'{value}"
    return value


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    actual_salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt, 120_000)
    return f"{actual_salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return hmac.compare_digest(actual, expected)


class InMemoryRateLimiter:
    """Simple sliding-window per-IP rate limiter for expensive ML/upload endpoints."""

    def __init__(self, max_requests_per_minute: int = 30) -> None:
        self.max_requests = max_requests_per_minute
        self.window_seconds = 60.0
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        bucket = self._hits[key]
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded for heavy operation. Please wait a minute and retry.",
            )
        bucket.append(now)


heavy_op_limiter = InMemoryRateLimiter(max_requests_per_minute=get_settings().rate_limit_per_minute)


def rate_limit_heavy_operation(request: Request) -> None:
    """FastAPI dependency enforcing rate limit on training/generation/upload routes."""
    client_host = request.client.host if request.client else "unknown"
    heavy_op_limiter.check(f"{client_host}:{request.url.path}")
