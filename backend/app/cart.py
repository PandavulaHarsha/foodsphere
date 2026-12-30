"""The shopping cart. A cart holds food from one restaurant only."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .catalog import takes_orders
from .coupons import apply_coupon, is_current
from .database import get_db
from .models import CartItem, Coupon, MenuItem, Restaurant, User
from .security import current_customer
from .settings import DEFAULTS, get_settings

router = APIRouter(prefix="/api/cart")

MAX_QUANTITY = 20
TAX_PERCENT = 5


def bill(
    item_total: int,
    delivery_fee: int = DEFAULTS["delivery_fee_paise"],
    free_from: int = DEFAULTS["free_delivery_from_paise"],
) -> tuple[int, int, int]:
    """Delivery fee, tax and the amount to pay, all in paise."""
    if item_total == 0:
        return 0, 0, 0
    fee = 0 if item_total >= free_from else delivery_fee
    tax = (item_total * TAX_PERCENT + 50) // 100
    return fee, tax, item_total + fee + tax


class Quantity(BaseModel):
    quantity: int = Field(ge=1, le=MAX_QUANTITY)


class CartLine(BaseModel):
    menu_item_id: int
    name: str
    price_paise: int
    image_url: str
    quantity: int
    line_total_paise: int


class CartOut(BaseModel):
    restaurant_id: int | None
    restaurant_name: str | None
    items: list[CartLine]
    item_total_paise: int
    delivery_fee_paise: int
    tax_paise: int
    total_paise: int
    coupon_code: str = ""
    discount_paise: int = 0
    coupon_error: str = ""


def lock_user(db: Session, user: User) -> None:
    """Makes changes to one user's cart happen one at a time, so double clicks cannot clash."""
    db.execute(select(User.id).where(User.id == user.id).with_for_update())


def cart_rows(db: Session, user: User) -> list[tuple[CartItem, MenuItem]]:
    query = (
        select(CartItem, MenuItem)
        .join(MenuItem, MenuItem.id == CartItem.menu_item_id)
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.id)
    )
    return [(line, item) for line, item in db.execute(query)]


def build_cart(db: Session, user: User, coupon: str = "") -> CartOut:
    """Prices and totals always come from the database, never from the browser."""
    rows = cart_rows(db, user)
    lines = [
        CartLine(
            menu_item_id=item.id,
            name=item.name,
            price_paise=item.price_paise,
            image_url=item.image_url,
            quantity=line.quantity,
            line_total_paise=item.price_paise * line.quantity,
        )
        for line, item in rows
    ]
    restaurant = db.get(Restaurant, rows[0][1].restaurant_id) if rows else None
    item_total = sum(line.line_total_paise for line in lines)
    amounts = get_settings(db)
    fee, tax, total = bill(item_total, amounts.delivery_fee_paise, amounts.free_delivery_from_paise)
    code, discount, problem = coupon.strip().upper(), 0, ""
    if code and lines:
        discount, problem = apply_coupon(db, user, code, item_total)
    return CartOut(
        restaurant_id=restaurant.id if restaurant else None,
        restaurant_name=restaurant.name if restaurant else None,
        items=lines,
        item_total_paise=item_total,
        delivery_fee_paise=fee,
        tax_paise=tax,
        total_paise=total - discount,
        coupon_code=code if discount else "",
        discount_paise=discount,
        coupon_error=problem,
    )


@router.get("", response_model=CartOut)
def get_cart(coupon: str = "", user: User = Depends(current_customer), db: Session = Depends(get_db)):
    return build_cart(db, user, coupon)


class CartCoupon(BaseModel):
    code: str
    title: str
    # What it would take off this cart, or the reason it cannot be used.
    discount_paise: int
    problem: str
    expires_on: date | None


@router.get("/coupons", response_model=list[CartCoupon])
def cart_coupons(user: User = Depends(current_customer), db: Session = Depends(get_db)):
    """Every current coupon, checked against this cart. The best one comes first."""
    item_total = build_cart(db, user).item_total_paise
    result = []
    for coupon in db.scalars(select(Coupon).order_by(Coupon.code)):
        if not is_current(coupon):
            continue
        discount, problem = apply_coupon(db, user, coupon.code, item_total)
        result.append(
            CartCoupon(code=coupon.code, title=coupon.title, discount_paise=discount, problem=problem,
                       expires_on=coupon.expires_on)
        )
    return sorted(result, key=lambda c: -c.discount_paise)


@router.put("/items/{menu_item_id}", response_model=CartOut)
def set_item(
    menu_item_id: int,
    data: Quantity,
    replace: bool = False,
    user: User = Depends(current_customer),
    db: Session = Depends(get_db),
):
    """Adds a dish or changes its quantity. `replace` empties a cart from another restaurant."""
    lock_user(db, user)
    item = db.get(MenuItem, menu_item_id)
    if item is None or not takes_orders(db, item.restaurant_id):
        raise HTTPException(404, "Dish not found")
    if not db.get(Restaurant, item.restaurant_id).is_open:
        raise HTTPException(409, "This restaurant is closed right now")
    if not item.is_available:
        raise HTTPException(409, "This dish is not available right now")
    rows = cart_rows(db, user)
    if any(other.restaurant_id != item.restaurant_id for _, other in rows):
        if not replace:
            raise HTTPException(409, "Your cart has food from another restaurant")
        db.execute(delete(CartItem).where(CartItem.user_id == user.id))
        rows = []
    line = next((line for line, other in rows if other.id == menu_item_id), None)
    if line is None:
        db.add(CartItem(user_id=user.id, menu_item_id=menu_item_id, quantity=data.quantity))
    else:
        line.quantity = data.quantity
    db.commit()
    return build_cart(db, user)


@router.delete("/items/{menu_item_id}", response_model=CartOut)
def remove_item(menu_item_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    db.execute(delete(CartItem).where(CartItem.user_id == user.id, CartItem.menu_item_id == menu_item_id))
    db.commit()
    return build_cart(db, user)
