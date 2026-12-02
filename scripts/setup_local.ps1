# SmartTower AI Local Setup Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "=== Setting up SmartTower AI Backend ===" -ForegroundColor Cyan
python -m venv backend\.venv
& .\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Write-Host "=== Initializing Database, Sample Data & ML Models ===" -ForegroundColor Cyan
Push-Location backend
& .\.venv\Scripts\python.exe -c "from app.database.session import init_db, SessionLocal; from app.services.pipeline_service import seed_demo_workspace_if_needed; init_db(); db = SessionLocal(); seed_demo_workspace_if_needed(db); db.close()"
Pop-Location

Write-Host "=== Setting up SmartTower AI Frontend ===" -ForegroundColor Cyan
Push-Location frontend
npm install
Pop-Location

Write-Host "Setup complete! Run .\scripts\run_demo.ps1 to launch backend & frontend." -ForegroundColor Green
