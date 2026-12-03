from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import require_roles
from app.db.session import get_db
from app.models import Expense, Invoice, Order, Payment, User
from app.schemas.erp import ExpenseCreate

router = APIRouter(prefix="/finance", tags=["Finance & Billing"])


@router.get("/summary")
def finance_summary(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    today = now.date()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    pay_q = db.query(Payment).join(Order).filter(Payment.payment_status == "PAID")
    exp_q = db.query(Expense)
    if restaurant_id:
        pay_q = pay_q.filter(Order.restaurant_id == restaurant_id)
        exp_q = exp_q.filter(Expense.restaurant_id == restaurant_id)

    payments = pay_q.all()
    expenses = exp_q.all()

    daily_rev = sum(float(p.amount) for p in payments if p.paid_at.date() == today)
    weekly_rev = sum(float(p.amount) for p in payments if p.paid_at.replace(tzinfo=timezone.utc) >= week_ago)
    monthly_rev = sum(float(p.amount) for p in payments if p.paid_at.replace(tzinfo=timezone.utc) >= month_ago)
    total_rev = sum(float(p.amount) for p in payments)
    total_exp = sum(float(e.amount) for e in expenses)

    return {
        "daily_revenue": round(daily_rev, 2),
        "weekly_revenue": round(weekly_rev, 2),
        "monthly_revenue": round(monthly_rev, 2),
        "total_revenue": round(total_rev, 2),
        "total_expenses": round(total_exp, 2),
        "net_profit": round(total_rev - total_exp, 2),
        "profit_margin_pct": round(((total_rev - total_exp) / total_rev * 100), 1) if total_rev > 0 else 0.0,
    }


@router.get("/invoices")
def list_invoices(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin", "customer")),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice).options(joinedload(Invoice.order).joinedload(Order.payment))
    if current_user.role.name == "customer":
        q = q.join(Order).filter(Order.customer_id == current_user.id)
    elif restaurant_id:
        q = q.join(Order).filter(Order.restaurant_id == restaurant_id)
    rows = q.order_by(Invoice.issued_at.desc()).limit(100).all()
    return [
        {
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "order_number": inv.order.order_number if inv.order else None,
            "tax_id": inv.tax_id,
            "subtotal": float(inv.subtotal),
            "tax_rate": float(inv.tax_rate),
            "tax_amount": float(inv.tax_amount),
            "delivery_fee": float(inv.delivery_fee),
            "total_amount": float(inv.total_amount),
            "payment_status": inv.order.payment.payment_status if inv.order and inv.order.payment else None,
            "payment_method": inv.order.payment.payment_method if inv.order and inv.order.payment else None,
            "issued_at": inv.issued_at,
        }
        for inv in rows
    ]


@router.post("/payments/{order_id}/refund")
def refund_payment(
    order_id: int,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    pay = db.query(Payment).filter(Payment.order_id == order_id).first()
    if not pay:
        raise HTTPException(status_code=404, detail="Payment not found")
    if pay.payment_status == "REFUNDED":
        raise HTTPException(status_code=400, detail="Payment already refunded")
    pay.payment_status = "REFUNDED"
    pay.refunded_at = datetime.now(timezone.utc)
    db.commit()
    return {"order_id": order_id, "payment_status": "REFUNDED"}


@router.get("/expenses")
def list_expenses(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Expense)
    if restaurant_id:
        q = q.filter(Expense.restaurant_id == restaurant_id)
    return q.order_by(Expense.expense_date.desc()).all()


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    exp = Expense(**payload.model_dump(), created_by=current_user.id)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp
