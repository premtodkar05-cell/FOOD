from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class SupplierCreate(BaseModel):
    restaurant_id: int
    name: str = Field(..., min_length=2, max_length=150)
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: str = Field(..., min_length=5, max_length=30)
    address: Optional[str] = None


class IngredientCreate(BaseModel):
    restaurant_id: int
    supplier_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., min_length=2, max_length=80)
    unit: str = Field(..., min_length=1, max_length=30)
    current_stock: Decimal = Field(default=Decimal("0"), ge=0)
    reorder_level: Decimal = Field(default=Decimal("10"), ge=0)
    unit_cost: Decimal = Field(default=Decimal("1.00"), ge=0)
    expiry_date: Optional[date] = None


class StockAdjustment(BaseModel):
    transaction_type: str  # STOCK_IN, STOCK_OUT, WASTAGE, ADJUSTMENT
    quantity: Decimal = Field(..., gt=0)
    notes: Optional[str] = None
    override_negative_stock: bool = False


class RecipeIngredientInput(BaseModel):
    ingredient_id: int
    quantity_required: Decimal = Field(..., gt=0)


class RecipeUpsert(BaseModel):
    food_item_id: int
    instructions: Optional[str] = None
    yield_servings: int = Field(default=1, ge=1)
    ingredients: List[RecipeIngredientInput]


class PurchaseOrderItemInput(BaseModel):
    ingredient_id: int
    quantity: Decimal = Field(..., gt=0)
    unit_cost: Decimal = Field(..., gt=0)


class PurchaseOrderCreate(BaseModel):
    restaurant_id: int
    supplier_id: int
    expected_date: Optional[date] = None
    items: List[PurchaseOrderItemInput] = Field(..., min_length=1)


class ExpenseCreate(BaseModel):
    restaurant_id: int
    category: str
    description: str
    amount: Decimal = Field(..., gt=0)
    expense_date: date


class EmployeeCreate(BaseModel):
    restaurant_id: int
    full_name: str
    email: str
    phone: str
    designation: str
    department: str
    base_salary: Decimal = Field(..., gt=0)
    hire_date: date


class AttendanceCreate(BaseModel):
    employee_id: int
    work_date: date
    status: str  # PRESENT, ABSENT, LATE, LEAVE
    check_in: Optional[str] = None
    check_out: Optional[str] = None
    leave_reason: Optional[str] = None


class ShiftCreate(BaseModel):
    employee_id: int
    restaurant_id: int
    shift_date: date
    shift_name: str
    start_time: str
    end_time: str


class PayrollCreate(BaseModel):
    employee_id: int
    pay_period: str
    bonus: Decimal = Decimal("0")
    deductions: Decimal = Decimal("0")
