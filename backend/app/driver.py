"""What a delivery partner does: take a ready order, collect it and hand it over."""
from datetime import timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import false, func, select, true
from sqlalchemy.orm import Session

from . import limiter
from .coupons import INDIA, today
from .database import get_db
from .models import DriverSkip, Order, OrderEvent, Restaurant, User
from .orders import OrderOut, order_out, set_status
from .paging import paginate
from .security import current_driver

router = APIRouter(prefix="/api/driver")


def approved_driver(user: User = Depends(current_driver)) -> User:
    if user.status != "approved":
        raise HTTPException(403, "Your account is not approved for deliveries")
    return user


# What a partner earns for each delivery, also when the customer paid no delivery fee.
PAY_PER_DELIVERY_PAISE = 4000


class Earnings(BaseModel):
    deliveries: int
    earned_paise: int
    # Cash taken from customers, to be handed to the company.
    cash_paise: int


class DriverProfile(BaseModel):
    name: str
    email: str
    phone: str
    vehicle_number: str
    status: str
    is_online: bool
    rating: float | None
    today: Earnings
    total: Earnings


def earnings(orders: list[Order]) -> Earnings:
    return Earnings(
        deliveries=len(orders),
        earned_paise=len(orders) * PAY_PER_DELIVERY_PAISE,
        cash_paise=sum(o.total_paise for o in orders if o.payment_method == "CASH"),
    )


@router.get("/me", response_model=DriverProfile)
def me(user: User = Depends(current_driver), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Order, OrderEvent.created_at)
        .join(OrderEvent, (OrderEvent.order_id == Order.id) & (OrderEvent.status == "DELIVERED"))
        .where(Order.driver_id == user.id, Order.status == "DELIVERED")
    ).all()
    # "Today" is the day in India, wherever the server is.
    done_today = [o for o, at in rows if at.replace(tzinfo=timezone.utc).astimezone(INDIA).date() == today()]
    stars = [o.driver_stars for o, _ in rows if o.driver_stars]
    return DriverProfile(
        name=user.name,
        email=user.email,
        phone=user.phone,
        vehicle_number=user.vehicle_number,
        status=user.status,
        is_online=user.is_online,
        rating=round(sum(stars) / len(stars), 1) if stars else None,
        today=earnings(done_today),
        total=earnings([o for o, _ in rows]),
    )


class Details(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    phone: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{10}$")]
    vehicle_number: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, max_length=20)] = ""


@router.put("/me", response_model=DriverProfile)
def change_details(data: Details, user: User = Depends(current_driver), db: Session = Depends(get_db)):
    user.name, user.phone, user.vehicle_number = data.name, data.phone, data.vehicle_number
    db.commit()
    return me(user, db)


class Online(BaseModel):
    is_online: bool


@router.put("/online", response_model=DriverProfile)
def set_online(data: Online, user: User = Depends(approved_driver), db: Session = Depends(get_db)):
    user.is_online = data.is_online
    db.commit()
    return me(user, db)


class DriverOrder(OrderOut):
    customer_name: str
    restaurant_address: str
    restaurant_phone: str


def driver_order(db: Session, order: Order) -> DriverOrder:
    restaurant = db.get(Restaurant, order.restaurant_id)
    details = order_out(db, order)
    # The customer's number is shown only once a partner has taken the order.
    if order.driver_id is None:
        details.customer_phone = ""
    return DriverOrder(
        **details.model_dump(),
        customer_name=db.get(User, order.user_id).name,
        restaurant_address=restaurant.address,
        restaurant_phone=restaurant.phone,
    )


class DriverOrderPage(BaseModel):
    items: list[DriverOrder]
    total: int
    page: int
    pages: int
    counts: dict[str, int]


@router.get("/orders", response_model=DriverOrderPage)
def orders(
    tab: Literal["available", "mine", "done"] = "available",
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(approved_driver),
    db: Session = Depends(get_db),
):
    skipped = select(DriverSkip.order_id).where(DriverSkip.driver_id == user.id)
    tabs = {
        "available": [Order.status == "READY", Order.driver_id.is_(None),
                      Order.id.not_in(skipped), true() if user.is_online else false()],
        "mine": [Order.status.in_(["READY", "OUT"]), Order.driver_id == user.id],
        "done": [Order.status == "DELIVERED", Order.driver_id == user.id],
    }
    order_by = Order.id.desc() if tab == "done" else Order.id
    rows, total, pages = paginate(db, select(Order).where(*tabs[tab]).order_by(order_by), page, page_size)
    return DriverOrderPage(
        items=[driver_order(db, order) for order in rows],
        total=total,
        page=page,
        pages=pages,
        counts={name: db.scalar(select(func.count()).where(*rules)) for name, rules in tabs.items()},
    )


def locked_order(db: Session, order_id: int) -> Order:
    # Locked, so two drivers cannot both take the same order.
    order = db.get(Order, order_id, with_for_update=True)
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


def own_delivery(db: Session, user: User, order_id: int) -> Order:
    order = locked_order(db, order_id)
    if order.driver_id != user.id:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/orders/{order_id}/claim", response_model=DriverOrder)
def claim(order_id: int, user: User = Depends(approved_driver), db: Session = Depends(get_db)):
    if not user.is_online:
        raise HTTPException(409, "Go online to take orders")
    order = locked_order(db, order_id)
    if order.status != "READY" or order.driver_id is not None:
        raise HTTPException(409, "This order is no longer available")
    order.driver_id = user.id
    db.commit()
    return driver_order(db, order)


@router.post("/orders/{order_id}/skip", status_code=204)
def skip(order_id: int, user: User = Depends(approved_driver), db: Session = Depends(get_db)):
    order = locked_order(db, order_id)
    if order.status != "READY" or order.driver_id is not None:
        raise HTTPException(409, "This order is no longer available")
    if db.get(DriverSkip, (user.id, order.id)) is None:
        db.add(DriverSkip(driver_id=user.id, order_id=order.id))
    db.commit()


@router.post("/orders/{order_id}/pickup", response_model=DriverOrder)
def pickup(order_id: int, user: User = Depends(approved_driver), db: Session = Depends(get_db)):
    order = own_delivery(db, user, order_id)
    if order.status != "READY":
        raise HTTPException(409, "This order has already changed. Please check its status.")
    set_status(db, order, "OUT")
    db.commit()
    return driver_order(db, order)


class Code(BaseModel):
    code: str = Field(max_length=4)


@router.post("/orders/{order_id}/deliver", response_model=DriverOrder)
def deliver(order_id: int, data: Code, user: User = Depends(approved_driver), db: Session = Depends(get_db)):
    order = own_delivery(db, user, order_id)
    if order.status != "OUT":
        raise HTTPException(409, "This order has already changed. Please check its status.")
    key = f"order:{order.id}"
    limiter.check(key)
    if data.code != order.delivery_code:
        limiter.record_failure(key)
        raise HTTPException(409, "That code is not right. Please ask the customer again.")
    set_status(db, order, "DELIVERED")
    db.commit()
    return driver_order(db, order)
