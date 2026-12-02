# SmartTower AI — Vercel Deployment & Operations Guide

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

## 2. Full-Stack Single-Project Deployment on Vercel (Vercel Services)

SmartTower AI is configured for **Vercel Services** via root [`vercel.json`](../vercel.json), deploying both the React/Vite frontend (`/`) and Python FastAPI backend (`/api`) under one Vercel project and one public domain:

- **Frontend service**: `frontend/` (`framework: "vite"`, output `dist/`, `VITE_API_BASE_URL=/api`)
- **Backend service**: `backend/` (`framework: "fastapi"`, `entrypoint: "main:app"`, runtime dependencies in `backend/requirements.txt`)
- **Routing precedence**: `/api/(.*)` routes directly to the FastAPI `backend` service (preserving `/api/*` paths without `/api/api` duplication); all other paths `/(.*)` route to `frontend` while preserving React Router refreshes.

### Step 1: Import Repository in Vercel
1. Open [vercel.com/new](https://vercel.com/new) and import `https://github.com/adiseshu143/SmartTowerAI`.
2. Verify project settings:
   - **Root Directory**: `./` (repository root)
   - **Application Preset**: `Services` (auto-detected from root `vercel.json`)

### Step 2: Connect Managed PostgreSQL (Required for Durable Production Persistence)
Vercel Serverless Functions have an ephemeral `/tmp` filesystem. Local SQLite cannot persist across cold starts or deployments.
1. In your Vercel project dashboard, open **Storage** → **Browse Marketplace** → select a free/hobby **PostgreSQL** integration (such as **Neon** or **Supabase**).
2. Connect the database to your project (`Production`, `Preview`, and `Development`).
3. Verify `DATABASE_URL` (or `POSTGRES_URL`) appears under **Settings → Environment Variables**. SmartTower AI automatically normalises `postgres://` and `postgresql://` URLs for SQLAlchemy + `psycopg2-binary`, creates all 11 relational tables, and runs additive schema migrations on cold start.

### Step 3: Optional Vercel Blob Storage (PDF Reports)
Generated Efficiency Assessment PDFs are automatically stored inside PostgreSQL (`reports.pdf_blob`) so downloads work immediately out-of-the-box. To additionally mirror generated PDFs into **Vercel Blob**:
1. Go to **Storage → Create Database → Blob** and link it to the project.
2. Confirm `BLOB_READ_WRITE_TOKEN` is set in **Settings → Environment Variables**.

### Step 4: Configure Environment Variables
Add these in **Vercel Project → Settings → Environment Variables** (never prefix private credentials with `VITE_`):

| Variable | Scope | Example / Value | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | Frontend | `/api` | Routes frontend calls to shared-domain `/api` backend service |
| `DATABASE_URL` | Backend (Secret) | Provided by Marketplace Postgres | Durable relational storage for buildings, datasets, models, anomalies, reports |
| `SECRET_KEY` | Backend (Secret) | Random 32+ char string | Application security secret |
| `CORS_ORIGINS` | Backend | `https://<your-project>.vercel.app` | Restricts cross-origin access (`VERCEL_URL` is also auto-allowed) |
| `BLOB_READ_WRITE_TOKEN` | Backend (Secret) | Provided by Vercel Blob (optional) | Mirrors generated PDFs to Vercel Blob |
| `MAX_UPLOAD_MB` | Backend | `4` | Keeps CSV uploads within Vercel's 4.5 MB serverless payload limit |

### Step 5: Deploy & Verify
1. Click **Deploy** (or push to `main` for automatic deployments).
2. Verify:
   - `https://<your-domain>/api/health` returns `{"status":"healthy","service":"SmartTower AI","runtime":"vercel"}`.
   - `https://<your-domain>/` loads the SmartTower AI platform and top-right status shows `API Connected`.
   - Direct refresh on `/dashboard`, `/efficiency`, `/ml-insights`, and `/reports` works without 404 errors.
   - Generating a PDF report and clicking **PDF** downloads a valid Efficiency Assessment PDF.

---

## 3. Fallback: Two Separate Vercel Projects (If Vercel Services Is Unavailable)
If your Vercel plan/account does not support grouped Services under one project, deploy both from the **same GitHub repository** as two Vercel projects:

### Project A — Backend (`smarttower-api`)
1. Import `adiseshu143/SmartTowerAI` → set **Root Directory** to `backend`.
2. Framework Preset: **FastAPI** (auto-detects `backend/main.py` and `backend/requirements.txt`).
3. Connect PostgreSQL (`DATABASE_URL`), optional Blob (`BLOB_READ_WRITE_TOKEN`), and set `CORS_ORIGINS=https://<frontend-project>.vercel.app`.
4. Deploy and copy the backend URL (e.g., `https://smarttower-api.vercel.app`).

### Project B — Frontend (`smarttower-web`)
1. Import `adiseshu143/SmartTowerAI` → set **Root Directory** to `frontend`.
2. Framework Preset: **Vite**, Build Command: `npm run build`, Output Directory: `dist` (`frontend/vercel.json` handles SPA rewrites).
3. Set Environment Variable `VITE_API_BASE_URL=https://smarttower-api.vercel.app/api`.
4. Deploy.

---

## 4. Serverless Constraints & Troubleshooting
- **Payload Limit**: Vercel Serverless Functions enforce a **4.5 MB** request/response body cap (`MAX_UPLOAD_MB=4`). Keep uploaded CSVs under 4 MB.
- **ML Training Duration**: `RandomForestRegressor` uses `n_estimators=60, max_depth=10, n_jobs=1` and caches serialized Joblib bundles in PostgreSQL (`model_runs.artifact_blob`) + `/tmp` so inference never retrains on every request.
- **Database Fallback Warning**: If `DATABASE_URL` is omitted, the backend temporarily falls back to `/tmp/smarttower/smarttower.db`, which resets between cold starts. Always connect PostgreSQL for production use.
