# SmartTower AI — Security Implementation

## Controls Implemented
1. **Input & Schema Validation**: All FastAPI request payloads are strictly validated using Pydantic v2 models (`schemas.py`).
2. **Parameterised ORM Queries**: All database access uses SQLAlchemy 2.0 ORM and bound parameters, preventing SQL injection.
3. **Restricted CORS**: `CORSMiddleware` restricts origins to configured `CORS_ORIGINS` (`http://localhost:5173`, `http://127.0.0.1:5173`), explicit HTTP methods, and explicit headers (`Content-Type`, `Authorization`).
4. **Safe CSV Upload & Processing**:
   - `.csv` extension enforcement and `15 MB` file-size limit (`MAX_UPLOAD_MB`).
   - Uploaded files are never executed or imported; parsed strictly as tabular data via `pandas.read_csv`.
   - UUID-prefixed sanitized filenames (`sanitize_filename`) stored strictly within `data/raw/`.
   - Validation rejects missing columns, negative consumption/occupancy values, and unparseable files with clear HTTP 400/413/422 errors.
5. **Path Traversal Protection**: `resolve_safe_path()` verifies that downloaded PDF report paths and stored files resolve strictly within their designated directory (`reports/`, `data/`).
6. **CSV Formula Injection Mitigation**: Exported string cells in `/api/reports/export/csv` are sanitized via `sanitize_csv_cell()` so leading `=`, `+`, `-`, `@` characters cannot execute spreadsheet formulas.
7. **Rate Limiting**: Heavy endpoints (`/api/datasets/upload`, `/api/datasets/generate`, `/api/ml/train`) enforce a per-IP sliding-window rate limiter (`InMemoryRateLimiter`).
8. **Credential & Secret Hygiene**: No hardcoded production secrets or API keys; `.env.example` documents environment configuration, and `hash_password()` / `verify_password()` provide PBKDF2-HMAC-SHA256 hashing for optional multi-user authentication.
