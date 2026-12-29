"""Checkout with a dummy payment, and past orders."""
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .cart import build_cart, cart_rows, lock_user
from .database import get_db
from .models import CartItem, Order, OrderItem, Restaurant, User
from .security import current_user

router = APIRouter(prefix="/api/orders")

# There is no real delivery, so the status simply moves forward with time.
STATUS_AFTER = [
    (timedelta(minutes=6), "Delivered"),
    (timedelta(minutes=3), "Out for delivery"),
    (timedelta(minutes=1), "Preparing"),
    (timedelta(), "Placed"),
]


def status_for(age: timedelta) -> str:
    return next((name for after, name in STATUS_AFTER if age >= after), "Placed")


class Checkout(BaseModel):
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]


class OrderLine(BaseModel):
    name: str
    price_paise: int
    quantity: int


class OrderOut(BaseModel):
    id: int
    restaurant_name: str
    status: str
    total_paise: int
    address: str
    payment_method: str
    created_at: datetime
    items: list[OrderLine]


def order_out(db: Session, order: Order, now: datetime) -> OrderOut:
    lines = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id))
    return OrderOut(
        id=order.id,
        restaurant_name=db.get(Restaurant, order.restaurant_id).name,
        status=status_for(now - order.created_at),
        total_paise=order.total_paise,
        address=order.address,
        payment_method=order.payment_method,
        created_at=order.created_at.replace(tzinfo=timezone.utc),
        items=[OrderLine(name=l.name, price_paise=l.price_paise, quantity=l.quantity) for l in lines],
    )


def database_time(db: Session) -> datetime:
    return db.scalar(select(func.localtimestamp()))


@router.post("", response_model=OrderOut, status_code=201)
def place_order(data: Checkout, user: User = Depends(current_user), db: Session = Depends(get_db)):
    lock_user(db, user)
    rows = cart_rows(db, user)
    if not rows:
        raise HTTPException(400, "Your cart is empty")
    if not all(item.is_available for _, item in rows):
        raise HTTPException(409, "A dish in your cart is no longer available. Please remove it.")
    cart = build_cart(db, user)
    order = Order(
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        total_paise=cart.total_paise,
        status="PLACED",
        address=data.address,
        payment_method="DUMMY",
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
    db.commit()
    return order_out(db, order, database_time(db))


@router.get("", response_model=list[OrderOut])
def my_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = database_time(db)
    orders = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()))
    return [order_out(db, order, now) for order in orders]
