from collections import defaultdict
from contextlib import asynccontextmanager
import time
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import admin, auth, delivery, employees, finance, inventory, orders, restaurants
from app.core.config import get_settings
from app.db.init_db import ensure_db_initialized

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_db_initialized()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="FoodFusion ERP — Smart Food Ordering & Restaurant Management System API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory rate limiter per IP
_rate_buckets: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60.0
    _rate_buckets[client_ip] = [ts for ts in _rate_buckets[client_ip] if ts > window_start]
    if len(_rate_buckets[client_ip]) >= settings.RATE_LIMIT_PER_MINUTE:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please retry shortly."},
        )
    _rate_buckets[client_ip].append(now)
    return await call_next(request)


app.include_router(auth.router, prefix="/api/v1")
app.include_router(restaurants.router, prefix="/api/v1")
app.include_router(orders.router, prefix="/api/v1")
app.include_router(inventory.router, prefix="/api/v1")
app.include_router(finance.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")
app.include_router(delivery.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "env": settings.APP_ENV,
        "frontend_url": "http://localhost:5173",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "api_v1": "/api/v1",
        },
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "foodfusion-erp-backend", "env": settings.APP_ENV}
