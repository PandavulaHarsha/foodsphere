"""Restaurants and their menus."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .database import get_db
from .models import MenuItem, Restaurant, Review

router = APIRouter(prefix="/api/restaurants")


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    category: str
    image_url: str
    rating: float
    delivery_minutes: int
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


class MenuOut(BaseModel):
    restaurant: RestaurantOut
    items: list[MenuItemOut]


def average_ratings(db: Session) -> dict[int, float]:
    query = select(Review.restaurant_id, func.avg(Review.stars)).group_by(Review.restaurant_id)
    return {restaurant_id: round(float(average), 1) for restaurant_id, average in db.execute(query)}


@router.get("", response_model=list[RestaurantOut])
def list_restaurants(q: str = "", db: Session = Depends(get_db)):
    """All restaurants, or those whose name, description or a dish matches the search."""
    q = q.strip()
    query = select(Restaurant).order_by(Restaurant.id)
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
    cheapest = dict(
        db.execute(select(MenuItem.restaurant_id, func.min(MenuItem.price_paise)).group_by(MenuItem.restaurant_id)).all()
    )
    ratings = average_ratings(db)
    found = []
    for restaurant in db.scalars(query):
        result = RestaurantOut.model_validate(restaurant)
        result.matching_dishes = dishes.get(restaurant.id, [])
        result.starting_price_paise = cheapest.get(restaurant.id, 0)
        result.rating = ratings.get(restaurant.id, result.rating)
        found.append(result)
    return found


@router.get("/{restaurant_id}/menu", response_model=MenuOut)
def menu(restaurant_id: int, db: Session = Depends(get_db)):
    restaurant = db.get(Restaurant, restaurant_id)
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
