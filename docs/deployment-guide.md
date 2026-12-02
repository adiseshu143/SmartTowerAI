# SmartTower AI — Local & Production Deployment Guide

## 1. Local Demonstration Setup (Windows PowerShell)

### Option A: Automated Setup & Launch
```powershell
.\scripts\setup_local.ps1
.\scripts\run_demo.ps1
```

### Option B: Step-by-Step Windows PowerShell Commands
```powershell
# 1. Create and activate Python virtual environment
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip

# 2. Install backend dependencies
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# 3. Initialise SQLite database, generate 90-day synthetic dataset & train ML models
cd backend
.\.venv\Scripts\python.exe -c "from app.database.session import init_db, SessionLocal; from app.services.pipeline_service import seed_demo_workspace_if_needed; init_db(); db = SessionLocal(); seed_demo_workspace_if_needed(db); db.close()"

# 4. Start FastAPI backend (port 8000)
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000

# 5. In a second PowerShell terminal, install frontend packages & run Vite dev server
cd ..\frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser (Swagger API docs at `http://127.0.0.1:8000/docs`).

## 2. Production Deployment Blueprint (Not Yet Deployed Publicly)
- **Frontend (Vercel / Static CDN)**:
  - Root directory: `frontend/`
  - Build command: `npm run build`
  - Output directory: `dist`
  - Env var: `VITE_API_BASE_URL=https://<your-api-domain>/api`
- **Backend (Render / Railway / Container)**:
  - Build command: `pip install -r backend/requirements.txt`
  - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Health check path: `/api/health`
  - Persistent disk mount for `ml_models/` and `reports/` (or object storage such as S3/GCS).
- **Database (Managed PostgreSQL)**:
  - Set `DATABASE_URL=postgresql+psycopg2://<user>:<pass>@<host>:5432/smarttower_ai`
  - Set `CORS_ORIGINS=https://<your-vercel-domain>`
- **Docker Compose**: Provided in `docker-compose.yml` for local PostgreSQL + FastAPI + Nginx validation.
