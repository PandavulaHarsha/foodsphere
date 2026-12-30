"""What the admin does: approve restaurants, manage coupons, and watch orders."""
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .coupons import today
from .database import get_db
from .driver import cash_due
from .make_user import make_user
from .models import NOT_COUNTED, Coupon, MenuItem, Order, OrderEvent, Restaurant, User
from .orders import OrderOut, expire_unanswered, order_out, set_status
from .paging import paginate
from .sales import Sales, sales
from .security import current_admin
from .settings import get_settings

# Every address here needs an admin, so no single one can be forgotten.
router = APIRouter(prefix="/api/admin", dependencies=[Depends(current_admin)])

Status = Literal["pending", "approved", "rejected"]
NO_PARTNER_WARNING = timedelta(minutes=10)


class Summary(BaseModel):
    restaurants: dict[str, int]
    customers: int
    drivers: dict[str, int]
    # Cooked food that no delivery partner has taken for a while.
    stuck_orders: list[int]
    orders: int
    # Cancelled and rejected orders are left out.
    order_value_paise: int


@router.get("/summary", response_model=Summary)
def summary(db: Session = Depends(get_db)):
    expire_unanswered(db)
    stuck = select(Order.id).join(OrderEvent, (OrderEvent.order_id == Order.id) & (OrderEvent.status == "READY")).where(
        Order.status == "READY",
        Order.driver_id.is_(None),
        OrderEvent.created_at < func.localtimestamp() - NO_PARTNER_WARNING,
    )
    per_status = dict(db.execute(select(Restaurant.status, func.count()).group_by(Restaurant.status)).all())
    drivers = dict(
        db.execute(select(User.status, func.count()).where(User.role == "driver").group_by(User.status)).all()
    )
    orders, value = db.execute(
        select(func.count(), func.coalesce(func.sum(Order.total_paise), 0)).where(
            Order.status.not_in(NOT_COUNTED)
        )
    ).one()
    return Summary(
        restaurants={name: per_status.get(name, 0) for name in ["pending", "approved", "rejected"]},
        customers=db.scalar(select(func.count()).where(User.role == "customer")),
        drivers={name: drivers.get(name, 0) for name in ["pending", "approved", "rejected"]},
        stuck_orders=sorted(set(db.scalars(stuck))),
        orders=orders,
        order_value_paise=value,
    )


@router.get("/sales", response_model=Sales)
def all_sales(db: Session = Depends(get_db)):
    return sales(db)


class AdminRestaurant(BaseModel):
    id: int
    name: str
    category: str
    description: str
    address: str
    phone: str
    status: str
    reject_reason: str
    dishes: int
    owner_name: str | None
    owner_email: str | None


def admin_restaurant(db: Session, restaurant: Restaurant) -> AdminRestaurant:
    owner = db.scalar(select(User).where(User.restaurant_id == restaurant.id))
    fields = ["id", "name", "category", "description", "address", "phone", "status", "reject_reason"]
    return AdminRestaurant(
        **{field: getattr(restaurant, field) for field in fields},
        dishes=db.scalar(select(func.count()).where(MenuItem.restaurant_id == restaurant.id)),
        owner_name=owner.name if owner else None,
        owner_email=owner.email if owner else None,
    )


class RestaurantPage(BaseModel):
    items: list[AdminRestaurant]
    total: int
    page: int
    pages: int


@router.get("/restaurants", response_model=RestaurantPage)
def restaurants(
    status: Status = "pending",
    q: str = "",
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = select(Restaurant).where(Restaurant.status == status)
    if q.strip():
        query = query.where(Restaurant.name.icontains(q.strip(), autoescape=True))
    rows, total, pages = paginate(db, query.order_by(Restaurant.id.desc()), page, page_size)
    return RestaurantPage(items=[admin_restaurant(db, r) for r in rows], total=total, page=page, pages=pages)


def find_restaurant(db: Session, restaurant_id: int) -> Restaurant:
    restaurant = db.get(Restaurant, restaurant_id, with_for_update=True)
    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")
    return restaurant


@router.post("/restaurants/{restaurant_id}/approve", response_model=AdminRestaurant)
def approve(restaurant_id: int, db: Session = Depends(get_db)):
    restaurant = find_restaurant(db, restaurant_id)
    restaurant.status, restaurant.reject_reason = "approved", ""
    db.commit()
    return admin_restaurant(db, restaurant)


class Reason(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


@router.post("/restaurants/{restaurant_id}/reject", response_model=AdminRestaurant)
def reject(restaurant_id: int, data: Reason, db: Session = Depends(get_db)):
    """Turns down a request, or takes an approved restaurant off the site."""
    restaurant = find_restaurant(db, restaurant_id)
    restaurant.status, restaurant.reject_reason = "rejected", data.reason
    db.commit()
    return admin_restaurant(db, restaurant)


class NewOwner(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: str
    password: str = Field(min_length=8, max_length=128)


@router.post("/restaurants/{restaurant_id}/owner", response_model=AdminRestaurant, status_code=201)
def add_owner(restaurant_id: int, data: NewOwner, db: Session = Depends(get_db)):
    """Gives a restaurant that has no owner a login."""
    restaurant = find_restaurant(db, restaurant_id)
    name = restaurant.name
    db.rollback()  # Releases the lock; make_user checks again in its own session.
    try:
        make_user("owner", data.email, data.name, data.password, name)
    except ValueError as problem:
        raise HTTPException(409, str(problem))
    return admin_restaurant(db, db.get(Restaurant, restaurant_id))


class CouponOut(BaseModel):
    code: str
    title: str
    minimum_paise: int
    flat_paise: int
    percent: int
    maximum_paise: int
    first_order_only: bool
    once_per_customer: bool
    expires_on: date | None
    active: bool
    used: int = 0
    discount_given_paise: int = 0


class CouponDetails(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    minimum_paise: int = Field(ge=100, le=10_000_000)
    flat_paise: int = Field(0, ge=0, le=1_000_000)
    percent: int = Field(0, ge=0, le=90)
    maximum_paise: int = Field(0, ge=0, le=1_000_000)
    first_order_only: bool = False
    once_per_customer: bool = False
    expires_on: date | None = None

    @model_validator(mode="after")
    def one_kind_of_discount(self):
        if bool(self.flat_paise) == bool(self.percent):
            raise ValueError("Give either an amount off or a percentage")
        if self.percent and not self.maximum_paise:
            raise ValueError("A percentage discount needs a maximum amount")
        if self.flat_paise > self.minimum_paise:
            raise ValueError("The amount off cannot be more than the minimum order")
        return self


class NewCoupon(CouponDetails):
    code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{3,20}$")]


def coupon_out(db: Session, coupon: Coupon) -> CouponOut:
    result = CouponOut.model_validate(coupon, from_attributes=True)
    result.used, result.discount_given_paise = db.execute(
        select(func.count(), func.coalesce(func.sum(Order.discount_paise), 0)).where(
            Order.coupon_code == coupon.code, Order.status.not_in(NOT_COUNTED)
        )
    ).one()
    return result


def find_coupon(db: Session, code: str) -> Coupon:
    coupon = db.get(Coupon, code)
    if coupon is None:
        raise HTTPException(404, "Coupon not found")
    return coupon


@router.get("/coupons", response_model=list[CouponOut])
def coupons(db: Session = Depends(get_db)):
    return [coupon_out(db, c) for c in db.scalars(select(Coupon).order_by(Coupon.code))]


@router.post("/coupons", response_model=CouponOut, status_code=201)
def add_coupon(data: NewCoupon, db: Session = Depends(get_db)):
    if db.get(Coupon, data.code):
        raise HTTPException(409, "This code already exists")
    if data.expires_on and data.expires_on < today():
        raise HTTPException(422, "The expiry date is in the past")
    coupon = Coupon(**data.model_dump(), active=True)
    db.add(coupon)
    db.commit()
    return coupon_out(db, coupon)


@router.put("/coupons/{code}/details", response_model=CouponOut)
def edit_coupon(code: str, data: CouponDetails, db: Session = Depends(get_db)):
    """The code itself stays, and orders already placed keep their discount."""
    coupon = find_coupon(db, code)
    for field, value in data.model_dump().items():
        setattr(coupon, field, value)
    db.commit()
    return coupon_out(db, coupon)


class Active(BaseModel):
    active: bool


@router.put("/coupons/{code}", response_model=CouponOut)
def switch_coupon(code: str, data: Active, db: Session = Depends(get_db)):
    coupon = find_coupon(db, code)
    coupon.active = data.active
    db.commit()
    return coupon_out(db, coupon)


class AdminOrder(OrderOut):
    customer_name: str


class OrderPage(BaseModel):
    items: list[AdminOrder]
    total: int
    page: int
    pages: int


@router.get("/orders", response_model=OrderPage)
def orders(
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    expire_unanswered(db)
    rows, total, pages = paginate(db, select(Order).order_by(Order.id.desc()), page, page_size)
    items = [
        AdminOrder(**order_out(db, order).model_dump(), customer_name=db.get(User, order.user_id).name)
        for order in rows
    ]
    return OrderPage(items=items, total=total, page=page, pages=pages)


class Driver(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    status: str
    vehicle_number: str
    cash_due_paise: int = 0


def driver_out(db: Session, user: User) -> Driver:
    result = Driver.model_validate(user, from_attributes=True)
    result.cash_due_paise = cash_due(db, user.id)
    return result


class Cash(BaseModel):
    # The amount the admin saw on screen, so a newer delivery is not marked by mistake.
    amount_paise: int = Field(gt=0)


@router.post("/drivers/{driver_id}/cash-received", response_model=Driver)
def cash_received(driver_id: int, data: Cash, db: Session = Depends(get_db)):
    user = db.get(User, driver_id, with_for_update=True)
    if user is None or user.role != "driver":
        raise HTTPException(404, "Delivery partner not found")
    owed = db.scalars(
        select(Order)
        .where(Order.driver_id == user.id, Order.status == "DELIVERED", Order.payment_method == "CASH",
               Order.cash_settled.is_(False))
        .with_for_update()
    ).all()
    if sum(order.total_paise for order in owed) != data.amount_paise:
        raise HTTPException(409, "The amount has changed. Please check it again.")
    for order in owed:
        order.cash_settled = True
    db.commit()
    return driver_out(db, user)


class Amounts(BaseModel):
    delivery_fee_paise: int = Field(ge=0, le=100_000)
    free_delivery_from_paise: int = Field(ge=0, le=10_000_000)
    driver_pay_paise: int = Field(ge=0, le=100_000)


@router.get("/settings", response_model=Amounts)
def read_settings(db: Session = Depends(get_db)):
    return Amounts.model_validate(get_settings(db), from_attributes=True)


@router.put("/settings", response_model=Amounts)
def save_settings(data: Amounts, db: Session = Depends(get_db)):
    """Used for orders and deliveries from now on. Past ones keep their amounts."""
    row = get_settings(db)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    db.add(row)
    db.commit()
    return data


@router.get("/drivers", response_model=list[Driver])
def drivers(status: Status = "pending", db: Session = Depends(get_db)):
    query = select(User).where(User.role == "driver", User.status == status).order_by(User.id.desc()).limit(100)
    return [driver_out(db, user) for user in db.scalars(query)]


@router.post("/drivers/{driver_id}/{action}", response_model=Driver)
def decide_driver(driver_id: int, action: Literal["approve", "reject"], db: Session = Depends(get_db)):
    user = db.get(User, driver_id, with_for_update=True)
    if user is None or user.role != "driver":
        raise HTTPException(404, "Delivery partner not found")
    user.status = "approved" if action == "approve" else "rejected"
    if user.status == "rejected":
        # Their unfinished orders go back to the list for another driver.
        unfinished = select(Order).where(Order.driver_id == user.id, Order.status.in_(["READY", "OUT"]))
        for order in db.scalars(unfinished.with_for_update()):
            order.driver_id = None
            set_status(db, order, "READY")
    db.commit()
    return driver_out(db, user)
