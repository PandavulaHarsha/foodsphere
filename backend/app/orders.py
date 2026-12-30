"""Checkout with a dummy payment, past orders, cancel and reorder."""
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .cart import CartOut, build_cart, cart_rows, lock_user
from .database import get_db
from .models import CartItem, MenuItem, Order, OrderItem, Restaurant, Review, User
from .paging import paginate
from .security import current_customer

router = APIRouter(prefix="/api/orders")

# The words people see for each stored status.
STATUS_NAMES = {
    "PLACED": "Placed",
    "ACCEPTED": "Preparing",
    "OUT": "Out for delivery",
    "DELIVERED": "Delivered",
    "CANCELLED": "Cancelled",
    "REJECTED": "Rejected",
}

# A restaurant with an owner account changes the status by hand. The others have nobody
# to do that, so their orders are stored as "AUTO" and move forward with time.
STATUS_AFTER = [
    (timedelta(minutes=6), "Delivered"),
    (timedelta(minutes=3), "Out for delivery"),
    (timedelta(minutes=1), "Preparing"),
    (timedelta(), "Placed"),
]


def status_for(age: timedelta) -> str:
    return next((name for after, name in STATUS_AFTER if age >= after), "Placed")


def current_status(order: Order, now: datetime) -> str:
    if order.status == "AUTO":
        return status_for(now - order.created_at)
    return STATUS_NAMES[order.status]


class Checkout(BaseModel):
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]
    payment_method: Literal["DEMO_UPI", "DEMO_CARD", "CASH"] = "DEMO_UPI"
    save_address: bool = False
    coupon: str = ""


class OrderLine(BaseModel):
    name: str
    price_paise: int
    quantity: int


class OrderOut(BaseModel):
    id: int
    restaurant_name: str
    status: str
    item_total_paise: int
    delivery_fee_paise: int
    tax_paise: int
    total_paise: int
    coupon_code: str
    discount_paise: int
    review_stars: int | None
    address: str
    payment_method: str
    created_at: datetime
    items: list[OrderLine]


def order_out(db: Session, order: Order, now: datetime) -> OrderOut:
    lines = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id))
    return OrderOut(
        id=order.id,
        restaurant_name=db.get(Restaurant, order.restaurant_id).name,
        status=current_status(order, now),
        item_total_paise=order.item_total_paise,
        delivery_fee_paise=order.delivery_fee_paise,
        tax_paise=order.tax_paise,
        total_paise=order.total_paise,
        coupon_code=order.coupon_code,
        discount_paise=order.discount_paise,
        review_stars=db.scalar(select(Review.stars).where(Review.order_id == order.id)),
        address=order.address,
        payment_method=order.payment_method,
        created_at=order.created_at.replace(tzinfo=timezone.utc),
        items=[OrderLine(name=l.name, price_paise=l.price_paise, quantity=l.quantity) for l in lines],
    )


def database_time(db: Session) -> datetime:
    return db.scalar(select(func.localtimestamp()))


@router.post("", response_model=OrderOut, status_code=201)
def place_order(data: Checkout, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    lock_user(db, user)
    rows = cart_rows(db, user)
    if not rows:
        raise HTTPException(400, "Your cart is empty")
    if not all(item.is_available for _, item in rows):
        raise HTTPException(409, "A dish in your cart is no longer available. Please remove it.")
    if db.get(Restaurant, rows[0][1].restaurant_id).status != "approved":
        raise HTTPException(409, "This restaurant is not taking orders right now")
    cart = build_cart(db, user, data.coupon)
    if cart.coupon_error:
        raise HTTPException(409, cart.coupon_error)
    order = Order(
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        item_total_paise=cart.item_total_paise,
        delivery_fee_paise=cart.delivery_fee_paise,
        tax_paise=cart.tax_paise,
        total_paise=cart.total_paise,
        coupon_code=cart.coupon_code,
        discount_paise=cart.discount_paise,
        status="PLACED" if db.scalar(select(User.id).where(User.restaurant_id == cart.restaurant_id)) else "AUTO",
        address=data.address,
        payment_method=data.payment_method,
    )
    db.add(order)
    db.flush()
    for line, item in rows:
        db.add(
            OrderItem(
                order_id=order.id,
                menu_item_id=item.id,
                name=item.name,
                price_paise=item.price_paise,
                quantity=line.quantity,
            )
        )
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    if data.save_address:
        user.address = data.address
    db.commit()
    return order_out(db, order, database_time(db))


class OrderPage(BaseModel):
    items: list[OrderOut]
    total: int
    page: int
    pages: int


@router.get("", response_model=OrderPage)
def my_orders(
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(5, ge=1, le=50),
    user: User = Depends(current_customer),
    db: Session = Depends(get_db),
):
    now = database_time(db)
    query = select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())
    orders, total, pages = paginate(db, query, page, page_size)
    return OrderPage(items=[order_out(db, order, now) for order in orders], total=total, page=page, pages=pages)


def own_order(db: Session, user: User, order_id: int, lock: bool = False) -> Order:
    order = db.get(Order, order_id, with_for_update=lock or None)
    # Someone else's order looks the same as a missing one.
    if order is None or order.user_id != user.id:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    lock_user(db, user)
    order = own_order(db, user, order_id, lock=True)
    now = database_time(db)
    if current_status(order, now) != "Placed":
        raise HTTPException(409, "This order can no longer be cancelled")
    order.status = "CANCELLED"
    db.commit()
    return order_out(db, order, now)


@router.post("/{order_id}/reorder", response_model=CartOut)
def reorder(order_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    """Replaces the cart with the dishes of an earlier order, at today's prices."""
    lock_user(db, user)
    order = own_order(db, user, order_id)
    lines = db.execute(
        select(OrderItem, MenuItem)
        .join(MenuItem, MenuItem.id == OrderItem.menu_item_id)
        .join(Restaurant, Restaurant.id == MenuItem.restaurant_id)
        .where(OrderItem.order_id == order.id, MenuItem.is_available, Restaurant.status == "approved")
        .order_by(OrderItem.id)
    ).all()
    if not lines:
        raise HTTPException(409, "None of these dishes are available right now")
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    for line, item in lines:
        db.add(CartItem(user_id=user.id, menu_item_id=item.id, quantity=line.quantity))
    db.commit()
    return build_cart(db, user)


class NewReview(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


@router.post("/{order_id}/review", response_model=OrderOut, status_code=201)
def review_order(order_id: int, data: NewReview, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    """One review for each delivered order."""
    lock_user(db, user)
    order = own_order(db, user, order_id)
    now = database_time(db)
    if current_status(order, now) != "Delivered":
        raise HTTPException(409, "You can rate an order after it is delivered")
    if db.scalar(select(Review.id).where(Review.order_id == order.id)):
        raise HTTPException(409, "You have already rated this order")
    db.add(
        Review(
            restaurant_id=order.restaurant_id,
            user_id=user.id,
            order_id=order.id,
            # Only the first name is shown to other people.
            author_name=user.name.split()[0],
            stars=data.stars,
            comment=data.comment,
        )
    )
    db.commit()
    return order_out(db, order, now)
