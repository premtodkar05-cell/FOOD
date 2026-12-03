from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import has_permission, record_audit_log, require_roles
from app.db.session import get_db
from app.models import (
    Ingredient,
    InventoryTransaction,
    PurchaseOrder,
    PurchaseOrderItem,
    Recipe,
    RecipeIngredient,
    Supplier,
    User,
)
from app.schemas.erp import (
    IngredientCreate,
    PurchaseOrderCreate,
    RecipeUpsert,
    StockAdjustment,
    SupplierCreate,
)

router = APIRouter(prefix="/inventory", tags=["Inventory & Procurement"])


@router.get("/ingredients")
def list_ingredients(
    restaurant_id: Optional[int] = Query(None),
    low_stock_only: bool = Query(False),
    expiring_days: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "kitchen_staff", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Ingredient).options(joinedload(Ingredient.supplier))
    if restaurant_id:
        q = q.filter(Ingredient.restaurant_id == restaurant_id)
    items = q.order_by(Ingredient.name.asc()).all()
    today = date.today()
    out = []
    for ing in items:
        is_low = Decimal(ing.current_stock) <= Decimal(ing.reorder_level)
        days_to_exp = (ing.expiry_date - today).days if ing.expiry_date else None
        is_expiring = days_to_exp is not None and days_to_exp <= (expiring_days or 5)
        if low_stock_only and not is_low:
            continue
        if expiring_days is not None and not is_expiring:
            continue
        out.append({
            "id": ing.id,
            "restaurant_id": ing.restaurant_id,
            "supplier_id": ing.supplier_id,
            "supplier_name": ing.supplier.name if ing.supplier else None,
            "name": ing.name,
            "category": ing.category,
            "unit": ing.unit,
            "current_stock": float(ing.current_stock),
            "reorder_level": float(ing.reorder_level),
            "unit_cost": float(ing.unit_cost),
            "stock_value": round(float(ing.current_stock) * float(ing.unit_cost), 2),
            "expiry_date": ing.expiry_date,
            "days_to_expiry": days_to_exp,
            "is_low_stock": is_low,
            "is_expiring_soon": is_expiring,
        })
    return out


@router.post("/ingredients", status_code=status.HTTP_201_CREATED)
def create_ingredient(
    payload: IngredientCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    ing = Ingredient(**payload.model_dump())
    db.add(ing)
    db.flush()
    if payload.current_stock > 0:
        db.add(
            InventoryTransaction(
                ingredient_id=ing.id,
                restaurant_id=ing.restaurant_id,
                transaction_type="STOCK_IN",
                quantity_delta=payload.current_stock,
                reference_type="MANUAL",
                notes="Initial stock entry",
                created_by=current_user.id,
            )
        )
    db.commit()
    db.refresh(ing)
    return {"id": ing.id, "name": ing.name, "current_stock": float(ing.current_stock)}


@router.post("/ingredients/{ingredient_id}/adjust")
def adjust_stock(
    ingredient_id: int,
    payload: StockAdjustment,
    request: Request,
    current_user: User = Depends(require_roles("restaurant_admin", "kitchen_staff", "super_admin")),
    db: Session = Depends(get_db),
):
    ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    tx_type = payload.transaction_type.upper()
    delta = payload.quantity if tx_type == "STOCK_IN" else -payload.quantity
    new_stock = Decimal(ing.current_stock) + delta

    if new_stock < Decimal("0"):
        if not (payload.override_negative_stock and has_permission(current_user, "inventory:override")):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot reduce stock below 0 (current: {ing.current_stock} {ing.unit}). Manager override required.",
            )
        new_stock = Decimal("0")

    ing.current_stock = new_stock
    db.add(
        InventoryTransaction(
            ingredient_id=ing.id,
            restaurant_id=ing.restaurant_id,
            transaction_type=tx_type,
            quantity_delta=delta,
            reference_type="MANUAL",
            notes=payload.notes,
            created_by=current_user.id,
        )
    )
    record_audit_log(db, current_user.id, "INVENTORY_ADJUST", "ingredient", ing.id, {"delta": float(delta), "type": tx_type}, request)
    db.commit()
    return {"id": ing.id, "current_stock": float(ing.current_stock)}


@router.get("/transactions")
def list_transactions(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(InventoryTransaction).options(joinedload(InventoryTransaction.ingredient))
    if restaurant_id:
        q = q.filter(InventoryTransaction.restaurant_id == restaurant_id)
    rows = q.order_by(InventoryTransaction.created_at.desc()).limit(100).all()
    return [
        {
            "id": t.id,
            "ingredient_id": t.ingredient_id,
            "ingredient_name": t.ingredient.name if t.ingredient else None,
            "transaction_type": t.transaction_type,
            "quantity_delta": float(t.quantity_delta),
            "reference_type": t.reference_type,
            "notes": t.notes,
            "created_at": t.created_at,
        }
        for t in rows
    ]


@router.get("/suppliers")
def list_suppliers(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Supplier)
    if restaurant_id:
        q = q.filter(Supplier.restaurant_id == restaurant_id)
    return q.all()


@router.post("/suppliers", status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    sup = Supplier(**payload.model_dump())
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup


@router.get("/purchase-orders")
def list_purchase_orders(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.supplier),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.ingredient),
    )
    if restaurant_id:
        q = q.filter(PurchaseOrder.restaurant_id == restaurant_id)
    rows = q.order_by(PurchaseOrder.created_at.desc()).all()
    return [
        {
            "id": po.id,
            "po_number": po.po_number,
            "restaurant_id": po.restaurant_id,
            "supplier_id": po.supplier_id,
            "supplier_name": po.supplier.name if po.supplier else None,
            "status": po.status,
            "total_cost": float(po.total_cost),
            "expected_date": po.expected_date,
            "received_at": po.received_at,
            "items": [
                {
                    "ingredient_id": it.ingredient_id,
                    "ingredient_name": it.ingredient.name if it.ingredient else None,
                    "quantity": float(it.quantity),
                    "unit_cost": float(it.unit_cost),
                }
                for it in po.items
            ],
        }
        for po in rows
    ]


@router.post("/purchase-orders", status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    total_cost = sum(it.quantity * it.unit_cost for it in payload.items)
    po = PurchaseOrder(
        restaurant_id=payload.restaurant_id,
        supplier_id=payload.supplier_id,
        po_number=f"PO-{uuid.uuid4().hex[:6].upper()}",
        status="PENDING",
        total_cost=total_cost,
        expected_date=payload.expected_date,
        items=[PurchaseOrderItem(**it.model_dump()) for it in payload.items],
    )
    db.add(po)
    db.commit()
    db.refresh(po)
    return {"id": po.id, "po_number": po.po_number, "total_cost": float(po.total_cost), "status": po.status}


@router.post("/purchase-orders/{po_id}/receive")
def receive_purchase_order(
    po_id: int,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.ingredient))
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.status == "RECEIVED":
        raise HTTPException(status_code=400, detail="Purchase order already received")

    po.status = "RECEIVED"
    po.received_at = datetime.now(timezone.utc)
    for item in po.items:
        ing = item.ingredient
        ing.current_stock = Decimal(ing.current_stock) + Decimal(item.quantity)
        db.add(
            InventoryTransaction(
                ingredient_id=ing.id,
                restaurant_id=po.restaurant_id,
                transaction_type="STOCK_IN",
                quantity_delta=item.quantity,
                reference_type="PURCHASE_ORDER",
                reference_id=po.id,
                notes=f"Received {po.po_number}",
                created_by=current_user.id,
            )
        )
    db.commit()
    return {"id": po.id, "po_number": po.po_number, "status": po.status}


@router.get("/recipes")
def list_recipes(
    current_user: User = Depends(require_roles("restaurant_admin", "kitchen_staff", "super_admin")),
    db: Session = Depends(get_db),
):
    recipes = (
        db.query(Recipe)
        .options(
            joinedload(Recipe.food_item),
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
        )
        .all()
    )
    return [
        {
            "id": r.id,
            "food_item_id": r.food_item_id,
            "food_item_name": r.food_item.name if r.food_item else None,
            "instructions": r.instructions,
            "yield_servings": r.yield_servings,
            "ingredients": [
                {
                    "ingredient_id": ri.ingredient_id,
                    "ingredient_name": ri.ingredient.name if ri.ingredient else None,
                    "unit": ri.ingredient.unit if ri.ingredient else None,
                    "quantity_required": float(ri.quantity_required),
                }
                for ri in r.ingredients
            ],
        }
        for r in recipes
    ]


@router.post("/recipes")
def upsert_recipe(
    payload: RecipeUpsert,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    recipe = db.query(Recipe).filter(Recipe.food_item_id == payload.food_item_id).first()
    if recipe:
        recipe.instructions = payload.instructions
        recipe.yield_servings = payload.yield_servings
        db.query(RecipeIngredient).filter(RecipeIngredient.recipe_id == recipe.id).delete()
    else:
        recipe = Recipe(
            food_item_id=payload.food_item_id,
            instructions=payload.instructions,
            yield_servings=payload.yield_servings,
        )
        db.add(recipe)
        db.flush()

    for ing_in in payload.ingredients:
        db.add(
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ing_in.ingredient_id,
                quantity_required=ing_in.quantity_required,
            )
        )
    db.commit()
    return {"id": recipe.id, "food_item_id": recipe.food_item_id}
