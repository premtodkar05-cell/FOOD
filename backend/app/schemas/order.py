from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class OrderItemInput(BaseModel):
    food_item_id: int
    quantity: int = Field(..., gt=0, le=50)


class OrderCreate(BaseModel):
    restaurant_id: int
    delivery_address: str = Field(..., min_length=5, max_length=500)
    payment_method: str = Field(default="CARD_SANDBOX")  # CARD_SANDBOX, CASH, UPI_SANDBOX
    priority: str = Field(default="NORMAL")
    notes: Optional[str] = Field(None, max_length=500)
    override_negative_stock: bool = False
    items: List[OrderItemInput] = Field(..., min_length=1)


class OrderStatusUpdate(BaseModel):
    status: str  # ACCEPTED, PREPARING, READY, PICKED UP, DELIVERED, REJECTED, CANCELLED
    priority: Optional[str] = None


class OrderItemOut(BaseModel):
    id: int
    food_item_id: int
    item_name: str
    quantity: int
    unit_price: float
    total_price: float


class OrderOut(BaseModel):
    id: int
    order_number: str
    customer_id: int
    customer_name: Optional[str] = None
    restaurant_id: int
    restaurant_name: Optional[str] = None
    delivery_address: str
    status: str
    priority: str
    subtotal: float
    tax_amount: float
    delivery_fee: float
    total_amount: float
    notes: Optional[str] = None
    payment_method: Optional[str] = None
    payment_status: Optional[str] = None
    invoice_number: Optional[str] = None
    items: List[OrderItemOut] = []
    created_at: datetime
    updated_at: datetime
