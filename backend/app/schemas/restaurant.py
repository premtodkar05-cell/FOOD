from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class FoodCategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    sort_order: int = 0


class FoodCategoryOut(FoodCategoryCreate):
    id: int
    restaurant_id: int
    is_active: bool

    class Config:
        from_attributes = True


class FoodItemCreate(BaseModel):
    category_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    price: Decimal = Field(..., gt=0)
    prep_time_mins: int = Field(default=15, ge=1, le=180)
    is_vegetarian: bool = False
    is_available: bool = True
    is_featured: bool = False
    calories: Optional[int] = None
    image_url: Optional[str] = None


class FoodItemUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0)
    prep_time_mins: Optional[int] = Field(None, ge=1, le=180)
    is_vegetarian: Optional[bool] = None
    is_available: Optional[bool] = None
    is_featured: Optional[bool] = None
    calories: Optional[int] = None
    image_url: Optional[str] = None


class FoodItemOut(BaseModel):
    id: int
    restaurant_id: int
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    name: str
    description: Optional[str] = None
    price: float
    prep_time_mins: int
    is_vegetarian: bool
    is_available: bool
    is_featured: bool
    calories: Optional[int] = None
    rating: float
    image_url: Optional[str] = None


class RestaurantCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    cuisine_type: str = Field(..., min_length=2, max_length=100)
    address: str = Field(..., min_length=3, max_length=255)
    city: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=5, max_length=30)
    email: str = Field(..., min_length=5, max_length=255)
    image_url: Optional[str] = None
    delivery_time_mins: int = 30
    min_order_amount: Decimal = Decimal("10.00")


class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cuisine_type: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    is_open: Optional[bool] = None
    is_active: Optional[bool] = None
    delivery_time_mins: Optional[int] = None


class RestaurantOut(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    cuisine_type: str
    address: str
    city: str
    phone: str
    email: str
    image_url: Optional[str] = None
    rating: float
    delivery_time_mins: int
    min_order_amount: float
    is_active: bool
    is_open: bool


class ReviewCreate(BaseModel):
    restaurant_id: int
    order_id: Optional[int] = None
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3, max_length=1000)
