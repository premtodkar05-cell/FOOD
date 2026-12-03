from decimal import Decimal
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.session import get_db
from app.models import Attendance, Employee, Payroll, Shift, User
from app.schemas.erp import AttendanceCreate, EmployeeCreate, PayrollCreate, ShiftCreate

router = APIRouter(prefix="/employees", tags=["Employee Management"])


@router.get("")
def list_employees(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Employee)
    if restaurant_id:
        q = q.filter(Employee.restaurant_id == restaurant_id)
    return q.order_by(Employee.full_name.asc()).all()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    emp = Employee(
        **payload.model_dump(),
        employee_code=f"EMP-{uuid.uuid4().hex[:5].upper()}",
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


@router.get("/attendance")
def list_attendance(
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Attendance).order_by(Attendance.work_date.desc()).limit(100).all()
    emp_map = {e.id: e.full_name for e in db.query(Employee).all()}
    return [
        {
            "id": a.id,
            "employee_id": a.employee_id,
            "employee_name": emp_map.get(a.employee_id, "Unknown"),
            "work_date": a.work_date,
            "status": a.status,
            "check_in": a.check_in,
            "check_out": a.check_out,
            "leave_reason": a.leave_reason,
        }
        for a in rows
    ]


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def record_attendance(
    payload: AttendanceCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    att = Attendance(**payload.model_dump())
    db.add(att)
    db.commit()
    db.refresh(att)
    return att


@router.get("/shifts")
def list_shifts(
    restaurant_id: Optional[int] = Query(None),
    current_user: User = Depends(require_roles("restaurant_admin", "kitchen_staff", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(Shift)
    if restaurant_id:
        q = q.filter(Shift.restaurant_id == restaurant_id)
    rows = q.order_by(Shift.shift_date.desc()).limit(100).all()
    emp_map = {e.id: e.full_name for e in db.query(Employee).all()}
    return [
        {
            "id": s.id,
            "employee_id": s.employee_id,
            "employee_name": emp_map.get(s.employee_id, "Unknown"),
            "shift_date": s.shift_date,
            "shift_name": s.shift_name,
            "start_time": s.start_time,
            "end_time": s.end_time,
        }
        for s in rows
    ]


@router.post("/shifts", status_code=status.HTTP_201_CREATED)
def create_shift(
    payload: ShiftCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    s = Shift(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("/payroll")
def list_payroll(
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Payroll).order_by(Payroll.paid_at.desc()).limit(100).all()
    emp_map = {e.id: e.full_name for e in db.query(Employee).all()}
    return [
        {
            "id": p.id,
            "employee_id": p.employee_id,
            "employee_name": emp_map.get(p.employee_id, "Unknown"),
            "pay_period": p.pay_period,
            "base_salary": float(p.base_salary),
            "bonus": float(p.bonus),
            "deductions": float(p.deductions),
            "net_pay": float(p.net_pay),
            "status": p.status,
            "paid_at": p.paid_at,
        }
        for p in rows
    ]


@router.post("/payroll", status_code=status.HTTP_201_CREATED)
def run_payroll(
    payload: PayrollCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    emp = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    net_pay = Decimal(emp.base_salary) + payload.bonus - payload.deductions
    p = Payroll(
        employee_id=emp.id,
        pay_period=payload.pay_period,
        base_salary=emp.base_salary,
        bonus=payload.bonus,
        deductions=payload.deductions,
        net_pay=net_pay,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p
