import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import FoodCategory, FoodImage, FoodItem, Restaurant, Review, User
from app.schemas.restaurant import (
    FoodCategoryCreate,
    FoodCategoryOut,
    FoodItemCreate,
    FoodItemOut,
    FoodItemUpdate,
    RestaurantCreate,
    RestaurantOut,
    RestaurantUpdate,
    ReviewCreate,
)

router = APIRouter(prefix="/restaurants", tags=["Restaurants & Menu"])


def _food_item_to_out(fi: FoodItem) -> FoodItemOut:
    primary_img = None
    if fi.images:
        primary_img = next((img.image_url for img in fi.images if img.is_primary), fi.images[0].image_url)
    return FoodItemOut(
        id=fi.id,
        restaurant_id=fi.restaurant_id,
        category_id=fi.category_id,
        category_name=fi.category.name if fi.category else None,
        name=fi.name,
        description=fi.description,
        price=float(fi.price),
        prep_time_mins=fi.prep_time_mins,
        is_vegetarian=fi.is_vegetarian,
        is_available=fi.is_available,
        is_featured=fi.is_featured,
        calories=fi.calories,
        rating=fi.rating,
        image_url=primary_img,
    )


def _restaurant_to_out(r: Restaurant) -> RestaurantOut:
    return RestaurantOut(
        id=r.id,
        name=r.name,
        slug=r.slug,
        description=r.description,
        cuisine_type=r.cuisine_type,
        address=r.address,
        city=r.city,
        phone=r.phone,
        email=r.email,
        image_url=r.image_url,
        rating=r.rating,
        delivery_time_mins=r.delivery_time_mins,
        min_order_amount=float(r.min_order_amount),
        is_active=r.is_active,
        is_open=r.is_open,
    )


@router.get("", response_model=list[RestaurantOut])
def list_restaurants(
    search: Optional[str] = Query(None),
    cuisine: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Restaurant).filter(Restaurant.is_active == True)
    if search:
        like = f"%{search}%"
        q = q.filter(Restaurant.name.ilike(like) | Restaurant.cuisine_type.ilike(like))
    if cuisine and cuisine.lower() != "all":
        q = q.filter(Restaurant.cuisine_type.ilike(f"%{cuisine}%"))
    return [_restaurant_to_out(r) for r in q.order_by(Restaurant.rating.desc()).all()]


@router.get("/foods/catalog", response_model=list[FoodItemOut])
def search_foods(
    search: Optional[str] = Query(None),
    restaurant_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    vegetarian: Optional[bool] = Query(None),
    max_price: Optional[float] = Query(None),
    available_only: bool = Query(True),
    db: Session = Depends(get_db),
):
    q = db.query(FoodItem).options(joinedload(FoodItem.images), joinedload(FoodItem.category))
    if available_only:
        q = q.filter(FoodItem.is_available == True)
    if restaurant_id:
        q = q.filter(FoodItem.restaurant_id == restaurant_id)
    if search:
        like = f"%{search}%"
        q = q.filter(FoodItem.name.ilike(like) | FoodItem.description.ilike(like))
    if vegetarian is not None:
        q = q.filter(FoodItem.is_vegetarian == vegetarian)
    if max_price is not None:
        q = q.filter(FoodItem.price <= max_price)
    items = q.order_by(FoodItem.is_featured.desc(), FoodItem.rating.desc()).all()
    if category and category.lower() != "all":
        items = [i for i in items if i.category and i.category.name.lower() == category.lower()]
    return [_food_item_to_out(fi) for fi in items]


@router.get("/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    r = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return _restaurant_to_out(r)


@router.post("", response_model=RestaurantOut, status_code=status.HTTP_201_CREATED)
def create_restaurant(
    payload: RestaurantCreate,
    current_user: User = Depends(require_roles("super_admin", "restaurant_admin")),
    db: Session = Depends(get_db),
):
    slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    if db.query(Restaurant).filter(Restaurant.slug == slug).first():
        slug = f"{slug}-{current_user.id}"
    r = Restaurant(**payload.model_dump(), slug=slug, owner_id=current_user.id)
    db.add(r)
    db.commit()
    db.refresh(r)
    return _restaurant_to_out(r)


@router.patch("/{restaurant_id}", response_model=RestaurantOut)
def update_restaurant(
    restaurant_id: int,
    payload: RestaurantUpdate,
    current_user: User = Depends(require_roles("super_admin", "restaurant_admin")),
    db: Session = Depends(get_db),
):
    r = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    return _restaurant_to_out(r)


@router.get("/{restaurant_id}/categories", response_model=list[FoodCategoryOut])
def list_categories(restaurant_id: int, db: Session = Depends(get_db)):
    return (
        db.query(FoodCategory)
        .filter(FoodCategory.restaurant_id == restaurant_id)
        .order_by(FoodCategory.sort_order)
        .all()
    )


@router.post("/{restaurant_id}/categories", response_model=FoodCategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    restaurant_id: int,
    payload: FoodCategoryCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    cat = FoodCategory(restaurant_id=restaurant_id, **payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.post("/{restaurant_id}/foods", response_model=FoodItemOut, status_code=status.HTTP_201_CREATED)
def create_food_item(
    restaurant_id: int,
    payload: FoodItemCreate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude={"image_url"})
    fi = FoodItem(restaurant_id=restaurant_id, **data)
    db.add(fi)
    db.flush()
    if payload.image_url:
        db.add(FoodImage(food_item_id=fi.id, image_url=payload.image_url, is_primary=True))
    db.commit()
    loaded = db.query(FoodItem).options(joinedload(FoodItem.images), joinedload(FoodItem.category)).get(fi.id)
    return _food_item_to_out(loaded)


@router.patch("/foods/{food_item_id}", response_model=FoodItemOut)
def update_food_item(
    food_item_id: int,
    payload: FoodItemUpdate,
    current_user: User = Depends(require_roles("restaurant_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    fi = db.query(FoodItem).options(joinedload(FoodItem.images), joinedload(FoodItem.category)).filter(FoodItem.id == food_item_id).first()
    if not fi:
        raise HTTPException(status_code=404, detail="Food item not found")
    updates = payload.model_dump(exclude_unset=True)
    image_url = updates.pop("image_url", None)
    for k, v in updates.items():
        setattr(fi, k, v)
    if image_url:
        if fi.images:
            fi.images[0].image_url = image_url
        else:
            db.add(FoodImage(food_item_id=fi.id, image_url=image_url, is_primary=True))
    db.commit()
    db.refresh(fi)
    return _food_item_to_out(fi)


@router.get("/{restaurant_id}/reviews")
def list_reviews(restaurant_id: int, db: Session = Depends(get_db)):
    reviews = db.query(Review).filter(Review.restaurant_id == restaurant_id).order_by(Review.created_at.desc()).all()
    return [
        {
            "id": rv.id,
            "restaurant_id": rv.restaurant_id,
            "customer_id": rv.customer_id,
            "rating": rv.rating,
            "comment": rv.comment,
            "sentiment": rv.sentiment,
            "sentiment_score": float(rv.sentiment_score) if rv.sentiment_score is not None else None,
            "created_at": rv.created_at,
        }
        for rv in reviews
    ]


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Lightweight deterministic sentiment fallback; AI service can also classify
    text_low = payload.comment.lower()
    pos_words = ("good", "great", "amazing", "hot", "fresh", "best", "love", "delicious", "fast", "extraordinary")
    neg_words = ("bad", "cold", "late", "soggy", "worst", "terrible", "slow", "lukewarm", "awful")
    pos_hits = sum(1 for w in pos_words if w in text_low)
    neg_hits = sum(1 for w in neg_words if w in text_low)
    if payload.rating >= 4 or pos_hits > neg_hits:
        sentiment, score = "POSITIVE", 0.88
    elif payload.rating <= 2 or neg_hits > pos_hits:
        sentiment, score = "NEGATIVE", 0.18
    else:
        sentiment, score = "NEUTRAL", 0.50

    rv = Review(
        customer_id=current_user.id,
        restaurant_id=payload.restaurant_id,
        order_id=payload.order_id,
        rating=payload.rating,
        comment=payload.comment,
        sentiment=sentiment,
        sentiment_score=score,
    )
    db.add(rv)
    db.commit()
    db.refresh(rv)
    return {
        "id": rv.id,
        "rating": rv.rating,
        "comment": rv.comment,
        "sentiment": rv.sentiment,
        "sentiment_score": float(rv.sentiment_score),
    }
