"""Restaurants a user has marked with a heart."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .database import get_db
from .models import Favourite, Restaurant, User
from .security import current_customer

router = APIRouter(prefix="/api/favourites")


def favourite_ids(db: Session, user: User) -> list[int]:
    query = select(Favourite.restaurant_id).where(Favourite.user_id == user.id).order_by(Favourite.restaurant_id)
    return list(db.scalars(query))


@router.get("", response_model=list[int])
def list_favourites(user: User = Depends(current_customer), db: Session = Depends(get_db)):
    return favourite_ids(db, user)


@router.put("/{restaurant_id}", response_model=list[int])
def add(restaurant_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    if db.get(Restaurant, restaurant_id) is None:
        raise HTTPException(404, "Restaurant not found")
    db.execute(insert(Favourite).values(user_id=user.id, restaurant_id=restaurant_id).on_conflict_do_nothing())
    db.commit()
    return favourite_ids(db, user)


@router.delete("/{restaurant_id}", response_model=list[int])
def remove(restaurant_id: int, user: User = Depends(current_customer), db: Session = Depends(get_db)):
    db.execute(delete(Favourite).where(Favourite.user_id == user.id, Favourite.restaurant_id == restaurant_id))
    db.commit()
    return favourite_ids(db, user)
