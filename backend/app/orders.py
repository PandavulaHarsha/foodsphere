"""Checkout with a dummy payment, past orders, cancel and reorder."""
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .addresses import remember
from .cart import CartOut, build_cart, cart_rows, lock_user
from .catalog import takes_orders
from .database import get_db
from .models import NOT_COUNTED, CartItem, MenuItem, Order, OrderEvent, OrderItem, Restaurant, Review, User
from .paging import paginate
from .security import current_customer

router = APIRouter(prefix="/api/orders")

# The words people see for each stored status. A person moves an order from one to the next.
STATUS_NAMES = {
    "PLACED": "Placed",
    "ACCEPTED": "Preparing",
    "READY": "Ready for pickup",
    "OUT": "Out for delivery",
    "DELIVERED": "Delivered",
    "CANCELLED": "Cancelled",
    "REJECTED": "Rejected",
    "EXPIRED": "Not answered",
}

# A restaurant has this long to accept or reject before the order is cancelled.
ANSWER_WITHIN = timedelta(minutes=5)


def expire_unanswered(db: Session) -> None:
    """Run before orders are read or changed, so no separate timer program is needed."""
    late = select(Order).where(Order.status == "PLACED", Order.created_at < func.localtimestamp() - ANSWER_WITHIN)
    orders = db.scalars(late.with_for_update(skip_locked=True)).all()
    for order in orders:
        set_status(db, order, "EXPIRED")
    if orders:
        db.commit()


def current_status(order: Order) -> str:
    return STATUS_NAMES[order.status]


def set_status(db: Session, order: Order, status: str) -> None:
    """Every change of status goes through here, so the timeline is complete."""
    order.status = status
    db.add(OrderEvent(order_id=order.id, status=status))


class Checkout(BaseModel):
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]
    payment_method: Literal["DEMO_UPI", "DEMO_CARD", "CASH"] = "DEMO_UPI"
    save_address: bool = False
    # The name the address is saved under.
    address_label: Literal["Home", "Office", "Other"] = "Home"
    phone: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{10}$")]
    instructions: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    coupon: str = ""


class OrderLine(BaseModel):
    name: str
    price_paise: int
    quantity: int


class Event(BaseModel):
    status: str
    at: datetime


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
    driver_name: str
    driver_phone: str
    # Filled in only for the customer who placed the order.
    delivery_code: str
    history: list[Event]
    customer_phone: str
    instructions: str
    prep_minutes: int | None
    driver_stars: int | None


def order_out(db: Session, order: Order, for_customer: bool = False) -> OrderOut:
    lines = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id))
    driver = db.get(User, order.driver_id) if order.driver_id else None
    show_code = for_customer and order.status not in ["DELIVERED", *NOT_COUNTED]
    events = db.scalars(select(OrderEvent).where(OrderEvent.order_id == order.id).order_by(OrderEvent.id))
    return OrderOut(
        customer_phone=order.customer_phone,
        instructions=order.instructions,
        prep_minutes=order.prep_minutes,
        driver_stars=order.driver_stars,
        history=[Event(status=STATUS_NAMES[e.status], at=e.created_at.replace(tzinfo=timezone.utc)) for e in events],
        driver_name=driver.name if driver else "",
        driver_phone=driver.phone if driver else "",
        delivery_code=order.delivery_code if show_code else "",
        id=order.id,
        restaurant_name=db.get(Restaurant, order.restaurant_id).name,
        status=current_status(order),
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


@router.post("", response_model=OrderOut, status_code=201)
def place_order(data: Checkout, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    expire_unanswered(db)
    lock_user(db, user)
    rows = cart_rows(db, user)
    if not rows:
        raise HTTPException(400, "Your cart is empty")
    if not all(item.is_available for _, item in rows):
        raise HTTPException(409, "A dish in your cart is no longer available. Please remove it.")
    if not takes_orders(db, rows[0][1].restaurant_id):
        raise HTTPException(409, "This restaurant is not taking orders right now")
    if not db.get(Restaurant, rows[0][1].restaurant_id).is_open:
        raise HTTPException(409, "This restaurant is closed right now")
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
        status="PLACED",
        delivery_code=f"{secrets.randbelow(10000):04d}",
        address=data.address,
        customer_phone=data.phone,
        instructions=data.instructions,
        payment_method=data.payment_method,
    )
    db.add(order)
    db.flush()
    set_status(db, order, "PLACED")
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
    # Kept so the next checkout does not ask again.
    user.phone = data.phone
    if data.save_address:
        user.address = data.address
        remember(db, user, data.address_label, data.address)
    db.commit()
    return order_out(db, order, for_customer=True)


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
    expire_unanswered(db)
    query = select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())
    orders, total, pages = paginate(db, query, page, page_size)
    return OrderPage(items=[order_out(db, order, for_customer=True) for order in orders], total=total, page=page, pages=pages)


def own_order(db: Session, user: User, order_id: int, lock: bool = False) -> Order:
    order = db.get(Order, order_id, with_for_update=lock or None)
    # Someone else's order looks the same as a missing one.
    if order is None or order.user_id != user.id:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    expire_unanswered(db)
    lock_user(db, user)
    order = own_order(db, user, order_id, lock=True)
    if order.status != "PLACED":
        raise HTTPException(409, "This order can no longer be cancelled")
    set_status(db, order, "CANCELLED")
    db.commit()
    return order_out(db, order, for_customer=True)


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


@router.get("/{order_id}", response_model=OrderOut)
def one_order(order_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    """Used for the bill."""
    expire_unanswered(db)
    return order_out(db, own_order(db, user, order_id), for_customer=True)


class NewReview(BaseModel):
    stars: int = Field(ge=1, le=5)
    # For the delivery partner, if there was one.
    driver_stars: int | None = Field(None, ge=1, le=5)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


@router.post("/{order_id}/review", response_model=OrderOut, status_code=201)
def review_order(order_id: int, data: NewReview, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    """One review for each delivered order."""
    lock_user(db, user)
    order = own_order(db, user, order_id)
    if order.status != "DELIVERED":
        raise HTTPException(409, "You can rate an order after it is delivered")
    if db.scalar(select(Review.id).where(Review.order_id == order.id)):
        raise HTTPException(409, "You have already rated this order")
    if order.driver_id:
        order.driver_stars = data.driver_stars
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
    return order_out(db, order, for_customer=True)
