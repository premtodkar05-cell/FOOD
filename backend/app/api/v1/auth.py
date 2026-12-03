from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user, record_audit_log
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import CustomerAddress, FoodItem, Notification, Role, User, Wishlist
from app.schemas.auth import (
    AddressCreate,
    AddressOut,
    NotificationOut,
    RefreshTokenRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_out(user: User) -> UserOut:
    role_name = user.role.name if user.role else "customer"
    perms = [p.code for p in user.role.permissions] if user.role else []
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=role_name,
        permissions=perms,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Public signup defaults to customer; only allow customer/delivery_partner self-registration
    requested_role = payload.role if payload.role in ("customer", "delivery_partner") else "customer"
    role = db.query(Role).options(joinedload(Role.permissions)).filter(Role.name == requested_role).first()
    if not role:
        raise HTTPException(status_code=500, detail="Role configuration missing")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit_log(db, user.id, "USER_REGISTER", "user", user.id, {"role": requested_role}, request)
    db.commit()
    db.refresh(user)

    user_loaded = db.query(User).options(joinedload(User.role).joinedload(Role.permissions)).get(user.id)
    access = create_access_token(user.id, {"role": requested_role})
    refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=refresh, user=_to_user_out(user_loaded))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.role).joinedload(Role.permissions))
        .filter(User.email == payload.email.lower())
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    role_name = user.role.name if user.role else "customer"
    record_audit_log(db, user.id, "USER_LOGIN", "user", user.id, {"role": role_name}, request)
    db.commit()

    access = create_access_token(user.id, {"role": role_name})
    refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=refresh, user=_to_user_out(user))


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    decoded = decode_refresh_token(payload.refresh_token)
    if not decoded or "sub" not in decoded:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    user = (
        db.query(User)
        .options(joinedload(User.role).joinedload(Role.permissions))
        .filter(User.id == int(decoded["sub"]))
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    role_name = user.role.name if user.role else "customer"
    return TokenResponse(
        access_token=create_access_token(user.id, {"role": role_name}),
        refresh_token=create_refresh_token(user.id),
        user=_to_user_out(user),
    )


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record_audit_log(db, current_user.id, "USER_LOGOUT", "user", current_user.id, None, request)
    db.commit()
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_out(current_user)


@router.get("/addresses", response_model=list[AddressOut])
def list_addresses(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(CustomerAddress).filter(CustomerAddress.user_id == current_user.id).all()


@router.post("/addresses", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def add_address(payload: AddressCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.is_default:
        db.query(CustomerAddress).filter(CustomerAddress.user_id == current_user.id).update({"is_default": False})
    addr = CustomerAddress(user_id=current_user.id, **payload.model_dump())
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return addr


@router.delete("/addresses/{address_id}")
def delete_address(address_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    addr = db.query(CustomerAddress).filter(CustomerAddress.id == address_id, CustomerAddress.user_id == current_user.id).first()
    if not addr:
        raise HTTPException(status_code=404, detail="Address not found")
    db.delete(addr)
    db.commit()
    return {"deleted": True}


@router.get("/wishlist")
def get_wishlist(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Wishlist).filter(Wishlist.user_id == current_user.id).all()
    item_ids = [r.food_item_id for r in rows]
    items = db.query(FoodItem).options(joinedload(FoodItem.images)).filter(FoodItem.id.in_(item_ids)).all() if item_ids else []
    return [
        {
            "id": fi.id,
            "restaurant_id": fi.restaurant_id,
            "name": fi.name,
            "price": float(fi.price),
            "image_url": fi.images[0].image_url if fi.images else None,
        }
        for fi in items
    ]


@router.post("/wishlist/{food_item_id}")
def toggle_wishlist(food_item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.query(Wishlist).filter(Wishlist.user_id == current_user.id, Wishlist.food_item_id == food_item_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"wishlisted": False}
    db.add(Wishlist(user_id=current_user.id, food_item_id=food_item_id))
    db.commit()
    return {"wishlisted": True}


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"is_read": True}
