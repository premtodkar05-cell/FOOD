# System Architecture — FoodFusion ERP

## High-Level Component Architecture

```mermaid
flowchart LR
  UI["React + TypeScript + Vite PWA (5173)"] -->|REST + JWT| API["FastAPI Backend (8000)"]
  API -->|SQLAlchemy + Alembic| DB[("PostgreSQL / SQLite")]
  API -->|HTTP JSON| AI["Python AI Engine (8001)"]
  AI -->|Joblib Models| ML["XGBoost / Random Forest / TF-IDF"]
```

## Order & Inventory Lifecycle

```mermaid
flowchart LR
  NEW["NEW"] --> ACCEPTED["ACCEPTED"]
  ACCEPTED --> PREPARING["PREPARING"]
  PREPARING --> READY["READY"]
  READY --> PICKED["PICKED UP"]
  PICKED --> DELIVERED["DELIVERED (Atomic Recipe Stock Deduction)"]
```

## Modularity for Future Mobile Clients
All business logic, validation, and RBAC live in the FastAPI `/api/v1` REST layer, allowing a future Flutter mobile client to consume the exact same JWT endpoints without duplicating business rules.
