from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.deps import create_notification, require_roles
from app.db.session import get_db
from app.models import Delivery, DeliveryPartner, Order, User

router = APIRouter(prefix="/delivery", tags=["Delivery Management"])


def _get_or_create_partner(db: Session, user: User) -> DeliveryPartner:
    partner = db.query(DeliveryPartner).filter(DeliveryPartner.user_id == user.id).first()
    if not partner:
        partner = DeliveryPartner(user_id=user.id, vehicle_type="E-Bike", vehicle_number=f"FF-{user.id:03d}")
        db.add(partner)
        db.commit()
        db.refresh(partner)
    return partner


@router.get("/profile")
def get_partner_profile(
    current_user: User = Depends(require_roles("delivery_partner", "super_admin")),
    db: Session = Depends(get_db),
):
    p = _get_or_create_partner(db, current_user)
    return {
        "id": p.id,
        "full_name": current_user.full_name,
        "vehicle_type": p.vehicle_type,
        "vehicle_number": p.vehicle_number,
        "is_available": p.is_available,
        "rating": float(p.rating),
        "total_deliveries": p.total_deliveries,
    }


@router.get("/orders")
def list_deliveries(
    current_user: User = Depends(require_roles("delivery_partner", "restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Delivery)
        .options(
            joinedload(Delivery.order).joinedload(Order.restaurant),
            joinedload(Delivery.order).joinedload(Order.customer),
            joinedload(Delivery.partner).joinedload(DeliveryPartner.user),
        )
        .order_by(Delivery.created_at.desc())
        .limit(80)
        .all()
    )
    return [
        {
            "id": d.id,
            "order_id": d.order_id,
            "order_number": d.order.order_number if d.order else None,
            "restaurant_name": d.order.restaurant.name if d.order and d.order.restaurant else None,
            "restaurant_address": d.order.restaurant.address if d.order and d.order.restaurant else None,
            "customer_name": d.order.customer.full_name if d.order and d.order.customer else None,
            "delivery_address": d.order.delivery_address if d.order else None,
            "total_amount": float(d.order.total_amount) if d.order else 0,
            "status": d.status,
            "partner_id": d.partner_id,
            "partner_name": d.partner.user.full_name if d.partner and d.partner.user else None,
            "pickup_time": d.pickup_time,
            "delivered_time": d.delivered_time,
        }
        for d in rows
    ]


@router.post("/{delivery_id}/accept")
def accept_delivery(
    delivery_id: int,
    current_user: User = Depends(require_roles("delivery_partner", "super_admin")),
    db: Session = Depends(get_db),
):
    d = db.query(Delivery).filter(Delivery.id == delivery_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Delivery record not found")
    if d.status != "UNASSIGNED":
        raise HTTPException(status_code=400, detail="Delivery is already assigned")
    partner = _get_or_create_partner(db, current_user)
    d.partner_id = partner.id
    d.status = "ASSIGNED"
    db.commit()
    return {"id": d.id, "status": d.status, "partner_id": partner.id}


@router.post("/{delivery_id}/pickup")
def confirm_pickup(
    delivery_id: int,
    current_user: User = Depends(require_roles("delivery_partner", "super_admin")),
    db: Session = Depends(get_db),
):
    d = db.query(Delivery).options(joinedload(Delivery.order)).filter(Delivery.id == delivery_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Delivery record not found")
    now = datetime.now(timezone.utc)
    d.status = "PICKED_UP"
    d.pickup_time = now
    if d.order:
        d.order.status = "PICKED UP"
        create_notification(
            db,
            d.order.customer_id,
            f"Order {d.order.order_number} Picked Up",
            "Your delivery partner has picked up your order and is on the way.",
            category="DELIVERY",
        )
    db.commit()
    return {"id": d.id, "status": d.status}


@router.post("/{delivery_id}/deliver")
def confirm_delivered(
    delivery_id: int,
    current_user: User = Depends(require_roles("delivery_partner", "super_admin")),
    db: Session = Depends(get_db),
):
    from app.api.v1.orders import _consume_inventory_for_order
    from app.models import KitchenOrder

    d = db.query(Delivery).options(joinedload(Delivery.order).joinedload(Order.items), joinedload(Delivery.order).joinedload(Order.payment)).filter(Delivery.id == delivery_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Delivery record not found")
    now = datetime.now(timezone.utc)
    d.status = "DELIVERED"
    d.delivered_time = now
    if d.partner_id:
        partner = db.query(DeliveryPartner).filter(DeliveryPartner.id == d.partner_id).first()
        if partner:
            partner.total_deliveries += 1
    if d.order and d.order.status != "DELIVERED":
        d.order.status = "DELIVERED"
        ko = db.query(KitchenOrder).filter(KitchenOrder.order_id == d.order.id).first()
        if ko:
            ko.status = "DELIVERED"
            ko.completed_at = now
        if d.order.payment and d.order.payment.payment_status == "PENDING":
            d.order.payment.payment_status = "PAID"
            d.order.payment.paid_at = now
        _consume_inventory_for_order(db, d.order, current_user, override_negative=True)
        create_notification(
            db,
            d.order.customer_id,
            f"Order {d.order.order_number} Delivered",
            "Your order has been delivered. Enjoy your meal!",
            category="DELIVERY",
        )
    db.commit()
    return {"id": d.id, "status": d.status}
