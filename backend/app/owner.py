"""What a restaurant owner does: handle orders and keep the menu up to date."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .catalog import MenuItemOut
from .database import get_db
from .models import MenuItem, Order, Restaurant, User
from .orders import OrderOut, expire_unanswered, order_out, set_status
from .paging import paginate
from .photos import NO_PHOTO, replace_photo
from .sales import Sales, sales
from .security import current_owner

router = APIRouter(prefix="/api/owner")

TABS = {
    "new": ["PLACED"],
    "active": ["ACCEPTED", "READY", "OUT"],
    "past": ["DELIVERED", "CANCELLED", "REJECTED", "EXPIRED"],
}
# action: (status the order must have, status it gets)
ACTIONS = {
    "accept": ("PLACED", "ACCEPTED"),
    "reject": ("PLACED", "REJECTED"),
    "ready": ("ACCEPTED", "READY"),
}


def own_restaurant(db: Session, user: User) -> Restaurant:
    restaurant = db.get(Restaurant, user.restaurant_id) if user.restaurant_id else None
    if restaurant is None:
        raise HTTPException(404, "No restaurant is linked to your account")
    return restaurant


class OwnerOrder(OrderOut):
    customer_name: str


def owner_order(db: Session, order: Order) -> OwnerOrder:
    details = order_out(db, order)
    return OwnerOrder(**details.model_dump(), customer_name=db.get(User, order.user_id).name)


class OwnerOrderPage(BaseModel):
    items: list[OwnerOrder]
    total: int
    page: int
    pages: int
    restaurant_name: str
    counts: dict[str, int]


class OwnerRestaurant(BaseModel):
    name: str
    status: str
    reject_reason: str
    dishes: int
    image_url: str
    is_open: bool


@router.get("/restaurant", response_model=OwnerRestaurant)
def restaurant_status(user: User = Depends(current_owner), db: Session = Depends(get_db)):
    restaurant = own_restaurant(db, user)
    dishes = db.scalar(select(func.count()).where(MenuItem.restaurant_id == restaurant.id))
    return OwnerRestaurant(
        name=restaurant.name, status=restaurant.status, reject_reason=restaurant.reject_reason, dishes=dishes,
        image_url=restaurant.image_url,
        is_open=restaurant.is_open,
    )


class Open(BaseModel):
    is_open: bool


@router.put("/restaurant/open", response_model=OwnerRestaurant)
def set_open(data: Open, user: User = Depends(current_owner), db: Session = Depends(get_db)):
    """A closed restaurant stays on the site but takes no new orders."""
    own_restaurant(db, user).is_open = data.is_open
    db.commit()
    return restaurant_status(user, db)


@router.post("/restaurant/photo", response_model=OwnerRestaurant)
def restaurant_photo(file: UploadFile, user: User = Depends(current_owner), db: Session = Depends(get_db)):
    restaurant = own_restaurant(db, user)
    restaurant.image_url = replace_photo(db, file, restaurant.image_url)
    db.commit()
    return restaurant_status(user, db)


@router.get("/orders", response_model=OwnerOrderPage)
def orders(
    tab: Literal["new", "active", "past"] = "new",
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(current_owner),
    db: Session = Depends(get_db),
):
    expire_unanswered(db)
    restaurant = own_restaurant(db, user)
    mine = Order.restaurant_id == restaurant.id
    per_status = dict(db.execute(select(Order.status, func.count()).where(mine).group_by(Order.status)).all())
    # Waiting orders are shown oldest first, so nobody is left behind.
    order_by = Order.id.desc() if tab == "past" else Order.id
    query = select(Order).where(mine, Order.status.in_(TABS[tab])).order_by(order_by)
    rows, total, pages = paginate(db, query, page, page_size)
    return OwnerOrderPage(
        items=[owner_order(db, order) for order in rows],
        total=total,
        page=page,
        pages=pages,
        restaurant_name=restaurant.name,
        counts={name: sum(per_status.get(s, 0) for s in statuses) for name, statuses in TABS.items()},
    )


class Preparation(BaseModel):
    prep_minutes: int = Field(20, ge=5, le=90)


@router.get("/sales", response_model=Sales)
def my_sales(user: User = Depends(current_owner), db: Session = Depends(get_db)):
    return sales(db, own_restaurant(db, user).id)


@router.post("/orders/{order_id}/{action}", response_model=OwnerOrder)
def change_order(
    order_id: int,
    action: Literal["accept", "reject", "ready"],
    data: Preparation | None = None,
    user: User = Depends(current_owner),
    db: Session = Depends(get_db),
):
    expire_unanswered(db)
    restaurant = own_restaurant(db, user)
    order = db.get(Order, order_id, with_for_update=True)
    if order is None or order.restaurant_id != restaurant.id:
        raise HTTPException(404, "Order not found")
    needed, new = ACTIONS[action]
    if order.status != needed:
        raise HTTPException(409, "This order has already changed. Please check its status.")
    set_status(db, order, new)
    if action == "accept":
        order.prep_minutes = (data or Preparation()).prep_minutes
    db.commit()
    return owner_order(db, order)


class Dish(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    price_paise: int = Field(ge=100, le=1_000_000)
    is_veg: bool
    is_bestseller: bool = False
    is_available: bool = True
    section: Literal["Starters", "Main course", "Breads", "Desserts", "Drinks"] = "Main course"


class OwnerMenu(BaseModel):
    restaurant_name: str
    items: list[MenuItemOut]


def check_name_is_free(db: Session, restaurant_id: int, name: str, item_id: int | None = None) -> None:
    same = select(MenuItem.id).where(
        MenuItem.restaurant_id == restaurant_id, func.lower(MenuItem.name) == name.lower()
    )
    if any(found != item_id for found in db.scalars(same)):
        raise HTTPException(409, "Your menu already has a dish with this name")


@router.get("/menu", response_model=OwnerMenu)
def menu(user: User = Depends(current_owner), db: Session = Depends(get_db)):
    restaurant = own_restaurant(db, user)
    items = db.scalars(select(MenuItem).where(MenuItem.restaurant_id == restaurant.id).order_by(MenuItem.id))
    return {"restaurant_name": restaurant.name, "items": list(items)}


@router.post("/menu", response_model=MenuItemOut, status_code=201)
def add_dish(data: Dish, user: User = Depends(current_owner), db: Session = Depends(get_db)):
    restaurant = own_restaurant(db, user)
    check_name_is_free(db, restaurant.id, data.name)
    item = MenuItem(restaurant_id=restaurant.id, image_url=NO_PHOTO, **data.model_dump())
    db.add(item)
    db.commit()
    return item


@router.put("/menu/{item_id}", response_model=MenuItemOut)
def change_dish(item_id: int, data: Dish, user: User = Depends(current_owner), db: Session = Depends(get_db)):
    """Old orders keep their own copy of the name and price, so they do not change."""
    restaurant = own_restaurant(db, user)
    item = db.get(MenuItem, item_id)
    if item is None or item.restaurant_id != restaurant.id:
        raise HTTPException(404, "Dish not found")
    check_name_is_free(db, restaurant.id, data.name, item.id)
    for field, value in data.model_dump().items():
        setattr(item, field, value)
    db.commit()
    return item


@router.post("/menu/{item_id}/photo", response_model=MenuItemOut)
def dish_photo(item_id: int, file: UploadFile, user: User = Depends(current_owner), db: Session = Depends(get_db)):
    restaurant = own_restaurant(db, user)
    item = db.get(MenuItem, item_id)
    if item is None or item.restaurant_id != restaurant.id:
        raise HTTPException(404, "Dish not found")
    item.image_url = replace_photo(db, file, item.image_url)
    db.commit()
    return item
