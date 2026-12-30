"""Order value for the last seven days and the best selling dishes."""
from datetime import timedelta, timezone

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .coupons import INDIA, today
from .models import Order, OrderItem


class Day(BaseModel):
    day: str
    orders: int
    value_paise: int


class Dish(BaseModel):
    name: str
    quantity: int


class Sales(BaseModel):
    days: list[Day]
    top_dishes: list[Dish]


def sales(db: Session, restaurant_id: int | None = None) -> Sales:
    """For one restaurant, or for all of them. Cancelled and rejected orders are left out."""
    rules = [Order.status.not_in(["CANCELLED", "REJECTED"])]
    if restaurant_id is not None:
        rules.append(Order.restaurant_id == restaurant_id)
    days = {today() - timedelta(days=back): [0, 0] for back in range(6, -1, -1)}
    for created, total in db.execute(select(Order.created_at, Order.total_paise).where(*rules)):
        day = created.replace(tzinfo=timezone.utc).astimezone(INDIA).date()
        if day in days:
            days[day][0] += 1
            days[day][1] += total
    quantity = func.sum(OrderItem.quantity)
    top = db.execute(
        select(OrderItem.name, quantity)
        .join(Order, Order.id == OrderItem.order_id)
        .where(*rules)
        .group_by(OrderItem.name)
        .order_by(quantity.desc(), OrderItem.name)
        .limit(5)
    )
    return Sales(
        days=[Day(day=str(day), orders=count, value_paise=value) for day, (count, value) in days.items()],
        top_dishes=[Dish(name=name, quantity=count) for name, count in top],
    )
