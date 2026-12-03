# FoodFusion ERP — Smart Food Ordering & Restaurant Management System

FoodFusion ERP is a modular, full-stack, database-driven food ordering and restaurant ERP platform connecting **Customers**, **Restaurant Administrators**, **Kitchen Staff**, **Delivery Partners**, and **Super Administrators**, powered by a dedicated **Python AI Intelligence Engine**.

## Key Capabilities

- **5 Role-Specific Interfaces**: Customer Ordering App, Restaurant Admin ERP, Kitchen Display System (KDS), Delivery Partner Portal, and Super Admin Control Plane.
- **Strict Enterprise Design System**: Solid-color palette (`#F26A21` Primary Orange, `#252525` Dark Charcoal, `#F7F7F5` Background, `#FFFFFF` Cards, `#E5E5E5` Borders) with **zero gradient colors**.
- **Transactional ERP Core**: Atomic recipe-based inventory deduction on order completion with negative-stock protection and manager override permissions, automated GST/tax-ready invoicing, sandbox payments, supplier POs, and HR/payroll.
- **Dedicated AI Microservice**: XGBoost & Random Forest demand forecasting, collaborative-filtering/popularity food recommendations, food waste & expiry risk detection, and TF-IDF + LogisticRegression customer sentiment analysis.

## Quick Start (Local Development)

1. **Backend API** (`http://localhost:8000`):
   ```powershell
   cd backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m app.db.seed
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
2. **AI Engine** (`http://localhost:8001`):
   ```powershell
   cd ai_engine
   .\.venv\Scripts\python.exe scripts/train_models.py
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8001
   ```
3. **Frontend PWA** (`http://localhost:5173`):
   ```powershell
   cd frontend
   npm run dev
   ```

## Demo Accounts (Seeded Sample Data)
All seeded demo accounts use password `FoodFusion@2026`:
- **Customer**: `customer@foodfusion.erp`
- **Restaurant Admin**: `owner@saffronember.com`
- **Kitchen Staff**: `chef@saffronember.com`
- **Delivery Partner**: `driver@foodfusion.erp`
- **Super Admin**: `superadmin@foodfusion.erp`

## Documentation Index
- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Installation Guide](docs/INSTALLATION_GUIDE.md)
- [Testing Report](docs/TESTING_REPORT.md)
- [AI Model Documentation](docs/AI_MODEL_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
