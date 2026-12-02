# SmartTower AI — Vercel & Neon PostgreSQL Deployment Guide

## 1. Local Development (Windows PowerShell)
```powershell
# 1. Create Python virtual environment & install full dev + test dependencies
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt

# 2. Initialize local SQLite DB, simulation dataset, and baseline models
cd backend
.\.venv\Scripts\python.exe -c "from app.database.session import init_db, SessionLocal; from app.services.pipeline_service import seed_demo_workspace_if_needed; init_db(); db = SessionLocal(); seed_demo_workspace_if_needed(db); db.close()"

# 3. Start Backend (http://127.0.0.1:8000) & Frontend (http://localhost:5173)
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
cd ..\frontend
npm install
npm run dev
```

---

## 2. Production Deployment on Vercel Services + Neon PostgreSQL

SmartTower AI is configured for **Vercel Services** via root [`vercel.json`](../vercel.json), pinning **Python 3.12** via [`.python-version`](../.python-version), [`backend/.python-version`](../backend/.python-version), and [`backend/pyproject.toml`](../backend/pyproject.toml) to prevent `vercel_runtime.vc_init` (`vc_handler`) mismatches.

- **Frontend service**: `frontend/` (`framework: "vite"`, output `dist/`, `VITE_API_BASE_URL=/api`)
- **Backend service**: `backend/` (`framework: "fastapi"`, `entrypoint: "main:app"`, runtime packages in `backend/requirements.txt`)
- **Database**: Neon PostgreSQL (`NEON_DATABASE_URL` prioritised over `DATABASE_URL`; never falls back silently to SQLite in production)

### Step 1: Connect Neon PostgreSQL in Vercel
1. In your Vercel project dashboard (`smarttowerai`), open **Storage** → **Neon** (already integrated).
2. Confirm these environment variables exist under **Settings → Environment Variables**:
   - `NEON_DATABASE_URL` (used at runtime with `NullPool` and `sslmode=require`)
   - `NEON_POSTGRES_URL`
   - `NEON_DATABASE_URL_UNPOOLED` (used by `scripts/init_neon_db.py` for schema migrations)
   - `DATABASE_URL`
3. Ensure `VITE_API_BASE_URL=/api`, `ENVIRONMENT=production`, `DEBUG=false`, `CORS_ORIGINS=https://smarttowerai.vercel.app`, `SECRET_KEY`, and `MAX_UPLOAD_MB=4` are set.
4. *(Recommended if Python bundle hits Lambda size limit)* Add `VERCEL_SUPPORT_LARGE_FUNCTIONS=1`.

### Step 2: Initialize the Neon Database (Idempotent Migration & Sample Import)
Run these exact Windows PowerShell commands from the project root to pull your Vercel Neon environment variables locally into `.env.local` (git-ignored) and initialize the schema + sample simulation dataset safely:

```powershell
# 1. Link local folder to your Vercel project (once) and pull Neon credentials into .env.local
vercel link
vercel env pull .env.local

# 2. Initialize all 11 tables, safe migrations, and import sample_building_dataset.csv idempotently
.\backend\.venv\Scripts\python.exe scripts\init_neon_db.py
```

`scripts/init_neon_db.py` uses `NEON_DATABASE_URL_UNPOOLED` (if available), creates all tables safely (`CREATE TABLE IF NOT EXISTS` + additive column checks), never overwrites existing records, and clearly marks imported sample records as `is_synthetic=True` (`source="synthetic"`).

### Step 3: Clean Redeploy on Vercel (Clear Build Cache)
Because Python runtime/dependency caches can retain older `vercel-runtime` artifacts:
1. Push the updated code to `main` on GitHub (`adiseshu143/SmartTowerAI`).
2. In Vercel Dashboard → **Deployments** → **Redeploy** and **uncheck "Use existing Build Cache"**.

### Step 4: Verify Production Endpoints
- `GET https://smarttowerai.vercel.app/api/health` → `200 OK` with `"status": "healthy"` and `"database": {"connected": true, "dialect": "postgresql", "source": "NEON_DATABASE_URL"}`.
- `GET https://smarttowerai.vercel.app/dashboard` → Loads building selector, `API Connected`, charts, anomalies, and recommendations.
- Generate & download PDF report on `/reports`.

---

## 3. Two-Project Vercel Fallback (If Grouped Services Is Unavailable)
1. **Backend Project** (`Root Directory = backend`): Framework Preset `FastAPI`, `backend/main.py`, Neon env vars, `CORS_ORIGINS=https://<frontend-domain>.vercel.app`.
2. **Frontend Project** (`Root Directory = frontend`): Framework Preset `Vite`, `VITE_API_BASE_URL=https://<backend-domain>.vercel.app/api`.
