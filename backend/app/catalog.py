"""Restaurants and their menus."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Numeric, and_, func, or_, select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Favourite, MenuItem, Restaurant, Review, User
from .paging import paginate
from .security import optional_user

router = APIRouter(prefix="/api/restaurants")


def visible():
    """Customers see approved restaurants that have an owner to take orders and at least one dish."""
    return and_(
        Restaurant.status == "approved",
        Restaurant.id.in_(select(MenuItem.restaurant_id)),
        Restaurant.id.in_(select(User.restaurant_id).where(User.restaurant_id.is_not(None))),
    )


def takes_orders(db: Session, restaurant_id: int) -> bool:
    return db.scalar(select(Restaurant.id).where(Restaurant.id == restaurant_id, visible())) is not None


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    category: str
    image_url: str
    rating: float
    delivery_minutes: int
    is_open: bool
    matching_dishes: list[str] = []
    starting_price_paise: int = 0


class MenuItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_paise: int
    image_url: str
    is_veg: bool
    is_available: bool
    description: str
    is_bestseller: bool
    section: str


class MenuOut(BaseModel):
    restaurant: RestaurantOut
    items: list[MenuItemOut]


def average_ratings(db: Session) -> dict[int, float]:
    query = select(Review.restaurant_id, func.avg(Review.stars)).group_by(Review.restaurant_id)
    return {restaurant_id: round(float(average), 1) for restaurant_id, average in db.execute(query)}


class RestaurantPage(BaseModel):
    items: list[RestaurantOut]
    total: int
    page: int
    pages: int
    # Every category, so the buttons do not change from page to page.
    categories: list[str]


@router.get("", response_model=RestaurantPage)
def list_restaurants(
    q: str = "",
    category: str = "",
    sort: Literal["recommended", "rating", "time", "price"] = "recommended",
    favourites: bool = False,
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(9, ge=1, le=50),
    user: User | None = Depends(optional_user),
    db: Session = Depends(get_db),
):
    """One page of restaurants. Searching, filtering and sorting apply to all pages."""
    q = q.strip()
    query = select(Restaurant).where(visible())
    dishes: dict[int, list[str]] = {}
    if q:
        matches = db.scalars(
            select(MenuItem).where(MenuItem.name.icontains(q, autoescape=True)).order_by(MenuItem.id)
        )
        for item in matches:
            dishes.setdefault(item.restaurant_id, []).append(item.name)
        query = query.where(
            or_(
                Restaurant.name.icontains(q, autoescape=True),
                Restaurant.description.icontains(q, autoescape=True),
                Restaurant.id.in_(dishes),
            )
        )
    if category:
        query = query.where(Restaurant.category == category)
    if favourites:
        if user is None:
            raise HTTPException(401, "Please log in again")
        query = query.where(Restaurant.id.in_(select(Favourite.restaurant_id).where(Favourite.user_id == user.id)))

    average = select(func.avg(Review.stars)).where(Review.restaurant_id == Restaurant.id).scalar_subquery()
    cheapest = (
        select(func.min(MenuItem.price_paise))
        .where(MenuItem.restaurant_id == Restaurant.id, MenuItem.is_available)
        .scalar_subquery()
    )
    order = {
        "recommended": [],
        # The same rounding as the number shown, so equal ratings stay in a steady order.
        "rating": [func.round(func.coalesce(average, Restaurant.rating).cast(Numeric), 1).desc()],
        "time": [Restaurant.delivery_minutes],
        "price": [cheapest],
    }[sort]
    rows, total, pages = paginate(db, query.order_by(*order, Restaurant.id), page, page_size)

    ratings = average_ratings(db)
    prices = dict(
        db.execute(select(MenuItem.restaurant_id, func.min(MenuItem.price_paise))
        .where(MenuItem.is_available)
        .group_by(MenuItem.restaurant_id)).all()
    )
    items = []
    for restaurant in rows:
        result = RestaurantOut.model_validate(restaurant)
        result.matching_dishes = dishes.get(restaurant.id, [])
        result.starting_price_paise = prices.get(restaurant.id, 0)
        result.rating = ratings.get(restaurant.id, result.rating)
        items.append(result)
    categories = db.scalars(select(Restaurant.category).where(visible()).group_by(Restaurant.category).order_by(func.min(Restaurant.id)))
    return RestaurantPage(items=items, total=total, page=page, pages=pages, categories=list(categories))


@router.get("/{restaurant_id}/menu", response_model=MenuOut)
def menu(restaurant_id: int, db: Session = Depends(get_db)):
    restaurant = db.scalar(select(Restaurant).where(Restaurant.id == restaurant_id, visible()))
    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")
    items = db.scalars(select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id))
    result = RestaurantOut.model_validate(restaurant)
    result.rating = average_ratings(db).get(restaurant.id, result.rating)
    return {"restaurant": result, "items": list(items)}


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    author_name: str
    stars: int
    comment: str


@router.get("/{restaurant_id}/reviews", response_model=list[ReviewOut])
def reviews(restaurant_id: int, db: Session = Depends(get_db)):
    query = select(Review).where(Review.restaurant_id == restaurant_id).order_by(Review.id.desc()).limit(20)
    return list(db.scalars(query))
