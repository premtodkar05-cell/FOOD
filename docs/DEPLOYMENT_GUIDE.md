# Deployment Guide — FoodFusion ERP

## Docker Compose (PostgreSQL + Backend + AI Engine + Frontend)

1. Configure environment variables in `.env` (set strong `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY`, and `POSTGRES_PASSWORD`).
2. Build and start all services:
   ```bash
   docker compose up --build -d
   ```
3. Services exposed:
   - **Frontend (Nginx)**: `http://localhost:5173`
   - **Backend API (FastAPI)**: `http://localhost:8000`
   - **AI Engine (FastAPI)**: `http://localhost:8001`
   - **PostgreSQL 16**: `localhost:5432`

## Production Checklist
- Set `DATABASE_URL=postgresql+psycopg://...` in production.
- Disable `DEBUG=false` and configure strict `CORS_ORIGINS`.
- Enable HTTPS/TLS termination via reverse proxy (Nginx / Caddy / Cloud Run).
- Replace sandbox payment (`CARD_SANDBOX`) and notification (`FCM_SANDBOX_MODE`) flags with live provider credentials when ready.
