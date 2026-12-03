# Installation Guide — FoodFusion ERP

## Prerequisites
- Python 3.12+ (or `uv`)
- Node.js 20+ & npm
- PostgreSQL 16+ (optional for local dev; SQLite fallback is configured by default)

## Step 1: Environment Files
Copy `.env.example` in root, `backend/.env.example`, `ai_engine/.env.example`, and `frontend/.env.example` to `.env` and update secrets for production.

## Step 2: Backend Setup
```powershell
cd backend
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
```

## Step 3: AI Engine Setup
```powershell
cd ai_engine
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.\.venv\Scripts\python.exe scripts/train_models.py
```

## Step 4: Frontend Setup
```powershell
cd frontend
npm install
npm run build
```
