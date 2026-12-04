from collections import defaultdict
from datetime import date, timedelta
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.deps import require_roles
from app.db.session import get_db
from app.models import (
    AuditLog,
    Delivery,
    Ingredient,
    KitchenOrder,
    Order,
    OrderItem,
    Restaurant,
    Review,
    Role,
    User,
)

router = APIRouter(prefix="/admin", tags=["Dashboard & Super Admin"])
settings = get_settings()


@router.get("/dashboard")
def get_dashboard_overview(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    order_q = db.query(Order).options(joinedload(Order.items), joinedload(Order.restaurant), joinedload(Order.customer))
    if restaurant_id:
        order_q = order_q.filter(Order.restaurant_id == restaurant_id)
    orders = order_q.order_by(Order.created_at.desc()).all()

    total_revenue = sum(float(o.total_amount) for o in orders if o.status not in ("CANCELLED", "REJECTED"))
    total_orders = len(orders)

    active_customers = db.query(User).join(Role).filter(Role.name == "customer", User.is_active == True).count()
    active_restaurants = db.query(Restaurant).filter(Restaurant.is_active == True).count()

    # Revenue trend (last 14 days)
    today = date.today()
    daily_map = defaultdict(lambda: {"revenue": 0.0, "orders": 0})
    for i in range(13, -1, -1):
        d_str = (today - timedelta(days=i)).isoformat()
        daily_map[d_str] = {"revenue": 0.0, "orders": 0}

    for o in orders:
        if o.status in ("CANCELLED", "REJECTED"):
            continue
        d_str = o.created_at.date().isoformat()
        if d_str in daily_map:
            daily_map[d_str]["revenue"] += float(o.total_amount)
            daily_map[d_str]["orders"] += 1

    revenue_trend = [
        {"date": d, "revenue": round(v["revenue"], 2), "orders": v["orders"]}
        for d, v in sorted(daily_map.items())
    ]

    # Top selling dishes
    dish_stats = defaultdict(lambda: {"name": "", "quantity": 0, "revenue": 0.0})
    for o in orders:
        if o.status in ("CANCELLED", "REJECTED"):
            continue
        for it in o.items:
            dish_stats[it.food_item_id]["name"] = it.item_name
            dish_stats[it.food_item_id]["quantity"] += it.quantity
            dish_stats[it.food_item_id]["revenue"] += float(it.total_price)
    top_dishes = sorted(dish_stats.values(), key=lambda x: x["quantity"], reverse=True)[:6]
    for d in top_dishes:
        d["revenue"] = round(d["revenue"], 2)

    # Kitchen status breakdown
    ko_q = db.query(KitchenOrder)
    if restaurant_id:
        ko_q = ko_q.filter(KitchenOrder.restaurant_id == restaurant_id)
    kitchen_counts = defaultdict(int)
    for ko in ko_q.all():
        kitchen_counts[ko.status] += 1

    # Inventory alerts (low stock or expiring <= 5 days)
    ing_q = db.query(Ingredient)
    if restaurant_id:
        ing_q = ing_q.filter(Ingredient.restaurant_id == restaurant_id)
    alerts = []
    for ing in ing_q.all():
        days_exp = (ing.expiry_date - today).days if ing.expiry_date else None
        low = float(ing.current_stock) <= float(ing.reorder_level)
        exp = days_exp is not None and days_exp <= 5
        if low or exp:
            alerts.append({
                "id": ing.id,
                "name": ing.name,
                "current_stock": float(ing.current_stock),
                "reorder_level": float(ing.reorder_level),
                "unit": ing.unit,
                "days_to_expiry": days_exp,
                "alert_type": "EXPIRY_AND_LOW" if (low and exp) else ("LOW_STOCK" if low else "EXPIRING_SOON"),
            })

    # Delivery performance
    deliveries = db.query(Delivery).all()
    deliv_total = len(deliveries)
    deliv_done = sum(1 for d in deliveries if d.status == "DELIVERED")
    deliv_active = sum(1 for d in deliveries if d.status in ("ASSIGNED", "PICKED_UP", "IN_TRANSIT"))

    # Recent reviews
    rev_q = db.query(Review)
    if restaurant_id:
        rev_q = rev_q.filter(Review.restaurant_id == restaurant_id)
    reviews = rev_q.order_by(Review.created_at.desc()).limit(6).all()

    return {
        "kpis": {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "active_customers": active_customers,
            "active_restaurants": active_restaurants,
        },
        "revenue_trend": revenue_trend,
        "top_dishes": top_dishes,
        "recent_orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "customer_name": o.customer.full_name if o.customer else "Guest",
                "restaurant_name": o.restaurant.name if o.restaurant else "Restaurant",
                "status": o.status,
                "total_amount": float(o.total_amount),
                "created_at": o.created_at,
            }
            for o in orders[:8]
        ],
        "inventory_alerts": alerts,
        "kitchen_status": dict(kitchen_counts),
        "delivery_performance": {
            "total": deliv_total,
            "delivered": deliv_done,
            "in_progress": deliv_active,
            "on_time_rate_pct": round((deliv_done / deliv_total * 100), 1) if deliv_total else 100.0,
        },
        "recent_reviews": [
            {
                "id": r.id,
                "rating": r.rating,
                "comment": r.comment,
                "sentiment": r.sentiment,
                "created_at": r.created_at,
            }
            for r in reviews
        ],
    }


@router.get("/users")
def list_users(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).options(joinedload(User.role)).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "phone": u.phone,
            "role": u.role.name if u.role else None,
            "is_active": u.is_active,
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    u.is_active = not u.is_active
    db.commit()
    return {"id": u.id, "is_active": u.is_active}


@router.get("/roles")
def list_roles(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).options(joinedload(Role.permissions)).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "permissions": [p.code for p in r.permissions],
        }
        for r in roles
    ]


@router.get("/audit-logs")
def list_audit_logs(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return logs


@router.get("/ai-insights")
async def get_ai_insights(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin", "customer")),
    db: Session = Depends(get_db),
):
    """Fetches AI predictions from the dedicated Python AI Engine service, passing live DB context."""
    orders = db.query(Order).options(joinedload(Order.items)).all()
    ingredients = db.query(Ingredient).all()
    reviews = db.query(Review).all()

    payload = {
        "restaurant_id": restaurant_id,
        "orders": [
            {
                "order_id": o.id,
                "customer_id": o.customer_id,
                "restaurant_id": o.restaurant_id,
                "created_at": o.created_at.isoformat(),
                "total_amount": float(o.total_amount),
                "items": [
                    {"food_item_id": it.food_item_id, "item_name": it.item_name, "quantity": it.quantity}
                    for it in o.items
                ],
            }
            for o in orders
        ],
        "ingredients": [
            {
                "id": ing.id,
                "name": ing.name,
                "category": ing.category,
                "unit": ing.unit,
                "current_stock": float(ing.current_stock),
                "reorder_level": float(ing.reorder_level),
                "unit_cost": float(ing.unit_cost),
                "expiry_date": ing.expiry_date.isoformat() if ing.expiry_date else None,
            }
            for ing in ingredients
        ],
        "reviews": [
            {"id": r.id, "rating": r.rating, "comment": r.comment}
            for r in reviews
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{settings.AI_ENGINE_URL}/predict/overview", json=payload)
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass

    return {
        "status": "ai_service_unavailable",
        "message": "AI Engine service on port 8001 is offline. Start ai_engine to view live ML predictions.",
        "is_demo_data": True,
    }


def _quote_ident(db: Session, name: str) -> str:
    return db.get_bind().dialect.identifier_preparer.quote(name)


@router.get("/database/tables")
def list_database_tables(
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    """Lists all database tables and current row counts for inspecting existing data."""
    bind = db.get_bind()
    inspector = inspect(bind)
    table_names = sorted(inspector.get_table_names())
    tables = []
    for name in table_names:
        q_name = _quote_ident(db, name)
        count = db.execute(text(f"SELECT COUNT(*) FROM {q_name}")).scalar() or 0
        tables.append({"name": name, "row_count": int(count)})
    return {
        "dialect": bind.dialect.name,
        "database_url": settings.DATABASE_URL.split("///")[-1] if settings.DATABASE_URL.startswith("sqlite") else bind.dialect.name,
        "tables": tables,
    }


@router.get("/database/tables/{table_name}")
def get_database_table_rows(
    table_name: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    """Returns paginated rows from an existing database table, redacting sensitive hash columns."""
    bind = db.get_bind()
    inspector = inspect(bind)
    valid_tables = set(inspector.get_table_names())
    if table_name not in valid_tables:
        raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")

    q_name = _quote_ident(db, table_name)
    total_rows = int(db.execute(text(f"SELECT COUNT(*) FROM {q_name}")).scalar() or 0)
    result = db.execute(
        text(f"SELECT * FROM {q_name} LIMIT :limit OFFSET :offset"),
        {"limit": limit, "offset": offset},
    )
    columns = list(result.keys())
    rows = []
    for row in result.mappings():
        cleaned = {}
        for col in columns:
            if col == "password_hash":
                cleaned[col] = "[REDACTED]"
            else:
                val = row[col]
                cleaned[col] = val if isinstance(val, (str, int, float, bool)) or val is None else str(val)
        rows.append(cleaned)

    return {
        "table": table_name,
        "columns": columns,
        "total_rows": total_rows,
        "limit": limit,
        "offset": offset,
        "rows": rows,
    }
