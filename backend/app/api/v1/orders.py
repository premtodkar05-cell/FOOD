from datetime import datetime, timezone
from decimal import Decimal
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import create_notification, get_current_user, has_permission, record_audit_log, require_roles
from app.db.session import get_db
from app.models import (
    Delivery,
    FoodItem,
    Ingredient,
    InventoryTransaction,
    Invoice,
    KitchenOrder,
    Order,
    OrderItem,
    Payment,
    Recipe,
    RecipeIngredient,
    User,
)
from app.schemas.order import OrderCreate, OrderItemOut, OrderOut, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["Orders & Kitchen"])

VALID_TRANSITIONS = {
    "NEW": {"ACCEPTED", "REJECTED", "CANCELLED"},
    "ACCEPTED": {"PREPARING", "CANCELLED"},
    "PREPARING": {"READY"},
    "READY": {"PICKED UP"},
    "PICKED UP": {"DELIVERED"},
    "DELIVERED": set(),
    "REJECTED": set(),
    "CANCELLED": set(),
}


def _order_to_out(o: Order) -> OrderOut:
    return OrderOut(
        id=o.id,
        order_number=o.order_number,
        customer_id=o.customer_id,
        customer_name=o.customer.full_name if o.customer else None,
        restaurant_id=o.restaurant_id,
        restaurant_name=o.restaurant.name if o.restaurant else None,
        delivery_address=o.delivery_address,
        status=o.status,
        priority=o.priority,
        subtotal=float(o.subtotal),
        tax_amount=float(o.tax_amount),
        delivery_fee=float(o.delivery_fee),
        total_amount=float(o.total_amount),
        notes=o.notes,
        payment_method=o.payment.payment_method if o.payment else None,
        payment_status=o.payment.payment_status if o.payment else None,
        invoice_number=o.invoice.invoice_number if o.invoice else None,
        items=[
            OrderItemOut(
                id=it.id,
                food_item_id=it.food_item_id,
                item_name=it.item_name,
                quantity=it.quantity,
                unit_price=float(it.unit_price),
                total_price=float(it.total_price),
            )
            for it in o.items
        ],
        created_at=o.created_at,
        updated_at=o.updated_at,
    )


def _consume_inventory_for_order(
    db: Session,
    order: Order,
    user: User,
    override_negative: bool = False,
) -> None:
    """Deducts ingredients atomically inside the active transaction based on recipe quantities."""
    for order_item in order.items:
        recipe = (
            db.query(Recipe)
            .options(joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient))
            .filter(Recipe.food_item_id == order_item.food_item_id)
            .first()
        )
        if not recipe:
            continue
        for ri in recipe.ingredients:
            ing: Ingredient = ri.ingredient
            required_qty = Decimal(ri.quantity_required) * Decimal(order_item.quantity)
            new_stock = Decimal(ing.current_stock) - required_qty
            if new_stock < Decimal("0"):
                if not (override_negative and has_permission(user, "inventory:override")):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Insufficient stock for '{ing.name}': available {ing.current_stock} {ing.unit}, required {required_qty} {ing.unit}",
                    )
                new_stock = Decimal("0")  # Clamped at 0 under DB constraint; override logged
            ing.current_stock = new_stock
            db.add(
                InventoryTransaction(
                    ingredient_id=ing.id,
                    restaurant_id=order.restaurant_id,
                    transaction_type="ORDER_CONSUMPTION",
                    quantity_delta=-required_qty,
                    reference_type="ORDER",
                    reference_id=order.id,
                    notes=f"Consumed by {order.order_number} ({order_item.item_name} x{order_item.quantity})",
                    created_by=user.id,
                )
            )


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def place_order(
    payload: OrderCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food_ids = [i.food_item_id for i in payload.items]
    foods = {
        fi.id: fi
        for fi in db.query(FoodItem).filter(
            FoodItem.id.in_(food_ids), FoodItem.restaurant_id == payload.restaurant_id
        ).all()
    }
    if len(foods) != len(set(food_ids)):
        raise HTTPException(status_code=400, detail="One or more food items do not belong to the selected restaurant")

    subtotal = Decimal("0.00")
    order_items_to_create = []
    max_prep = 15
    for item_in in payload.items:
        fi = foods[item_in.food_item_id]
        if not fi.is_available:
            raise HTTPException(status_code=400, detail=f"'{fi.name}' is currently unavailable")
        line_total = (Decimal(fi.price) * item_in.quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        max_prep = max(max_prep, fi.prep_time_mins)
        order_items_to_create.append(
            OrderItem(
                food_item_id=fi.id,
                item_name=fi.name,
                quantity=item_in.quantity,
                unit_price=fi.price,
                total_price=line_total,
            )
        )

    tax_amount = (subtotal * Decimal("0.05")).quantize(Decimal("0.01"))
    delivery_fee = Decimal("2.99")
    total_amount = subtotal + tax_amount + delivery_fee
    code = uuid.uuid4().hex[:6].upper()

    order = Order(
        order_number=f"FF-{code}",
        customer_id=current_user.id,
        restaurant_id=payload.restaurant_id,
        delivery_address=payload.delivery_address,
        status="NEW",
        priority=payload.priority,
        subtotal=subtotal,
        tax_amount=tax_amount,
        delivery_fee=delivery_fee,
        total_amount=total_amount,
        notes=payload.notes,
        items=order_items_to_create,
    )
    db.add(order)
    db.flush()

    payment_status = "PENDING" if payload.payment_method == "CASH" else "PAID"
    db.add(
        Payment(
            order_id=order.id,
            payment_method=payload.payment_method,
            payment_status=payment_status,
            amount=total_amount,
            transaction_ref=f"TXN-{uuid.uuid4().hex[:10].upper()}",
        )
    )
    db.add(
        Invoice(
            order_id=order.id,
            invoice_number=f"INV-{code}",
            subtotal=subtotal,
            tax_rate=Decimal("5.00"),
            tax_amount=tax_amount,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
        )
    )
    db.add(
        KitchenOrder(
            order_id=order.id,
            restaurant_id=payload.restaurant_id,
            status="NEW",
            priority=payload.priority,
            estimated_prep_mins=max_prep,
        )
    )

    create_notification(
        db,
        current_user.id,
        "Order Placed",
        f"Order {order.order_number} received (${total_amount}). Sent to kitchen!",
        category="ORDER",
    )
    record_audit_log(db, current_user.id, "ORDER_CREATE", "order", order.id, {"total": float(total_amount)}, request)
    db.commit()

    loaded = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.customer),
            joinedload(Order.restaurant),
            joinedload(Order.payment),
            joinedload(Order.invoice),
        )
        .get(order.id)
    )
    return _order_to_out(loaded)


@router.get("", response_model=list[OrderOut])
def list_orders(
    restaurant_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Order).options(
        joinedload(Order.items),
        joinedload(Order.customer),
        joinedload(Order.restaurant),
        joinedload(Order.payment),
        joinedload(Order.invoice),
    )
    role_name = current_user.role.name if current_user.role else "customer"
    if role_name == "customer":
        q = q.filter(Order.customer_id == current_user.id)
    elif restaurant_id:
        q = q.filter(Order.restaurant_id == restaurant_id)

    if status_filter:
        q = q.filter(Order.status == status_filter)
    return [_order_to_out(o) for o in q.order_by(Order.created_at.desc()).limit(100).all()]


@router.get("/kitchen/queue")
def kitchen_queue(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("kitchen_staff", "restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = (
        db.query(KitchenOrder)
        .options(joinedload(KitchenOrder.order).joinedload(Order.items), joinedload(KitchenOrder.order).joinedload(Order.restaurant))
        .order_by(KitchenOrder.created_at.asc())
    )
    if restaurant_id:
        q = q.filter(KitchenOrder.restaurant_id == restaurant_id)
    rows = q.all()
    return [
        {
            "id": ko.id,
            "order_id": ko.order_id,
            "order_number": ko.order.order_number,
            "restaurant_id": ko.restaurant_id,
            "restaurant_name": ko.order.restaurant.name if ko.order.restaurant else None,
            "status": ko.status,
            "priority": ko.priority,
            "estimated_prep_mins": ko.estimated_prep_mins,
            "notes": ko.order.notes,
            "items": [
                {"item_name": it.item_name, "quantity": it.quantity}
                for it in ko.order.items
            ],
            "created_at": ko.created_at,
            "accepted_at": ko.accepted_at,
            "started_at": ko.started_at,
            "ready_at": ko.ready_at,
        }
        for ko in rows
    ]


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    request: Request,
    override_negative_stock: bool = Query(False),
    current_user: User = Depends(require_roles("kitchen_staff", "restaurant_admin", "delivery_partner", "super_admin")),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.customer),
            joinedload(Order.restaurant),
            joinedload(Order.payment),
            joinedload(Order.invoice),
            joinedload(Order.kitchen_order),
        )
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    new_status = payload.status.upper()
    if new_status not in VALID_TRANSITIONS.get(order.status, set()):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid order transition from {order.status} to {new_status}",
        )

    now = datetime.now(timezone.utc)
    order.status = new_status
    if payload.priority:
        order.priority = payload.priority

    if order.kitchen_order:
        order.kitchen_order.status = new_status
        if payload.priority:
            order.kitchen_order.priority = payload.priority
        if new_status == "ACCEPTED":
            order.kitchen_order.accepted_at = now
            order.kitchen_order.assigned_chef_id = current_user.id
        elif new_status == "PREPARING":
            order.kitchen_order.started_at = now
        elif new_status == "READY":
            order.kitchen_order.ready_at = now
            # Create unassigned delivery record if not exists
            if not db.query(Delivery).filter(Delivery.order_id == order.id).first():
                db.add(Delivery(order_id=order.id, status="UNASSIGNED"))
        elif new_status in ("PICKED UP", "DELIVERED"):
            order.kitchen_order.completed_at = now

    if new_status == "DELIVERED":
        # Transactional recipe-based inventory deduction on completed order
        _consume_inventory_for_order(db, order, current_user, override_negative=override_negative_stock)
        if order.payment and order.payment.payment_status == "PENDING":
            order.payment.payment_status = "PAID"
            order.payment.paid_at = now

    create_notification(
        db,
        order.customer_id,
        f"Order {order.order_number} — {new_status}",
        f"Your order from {order.restaurant.name if order.restaurant else 'restaurant'} is now {new_status}.",
        category="ORDER",
    )
    record_audit_log(db, current_user.id, "ORDER_STATUS_UPDATE", "order", order.id, {"status": new_status}, request)
    db.commit()
    db.refresh(order)
    return _order_to_out(order)
