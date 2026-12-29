"""Discount codes. They are fixed sample data: change them here."""
from dataclasses import dataclass

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Order, User

router = APIRouter(prefix="/api/coupons")


@dataclass(frozen=True)
class Coupon:
    code: str
    title: str
    minimum_paise: int
    flat_paise: int = 0
    percent: int = 0
    maximum_paise: int = 0
    first_order_only: bool = False


COUPONS = {
    c.code: c
    for c in [
        Coupon("FIRST50", "₹50 off your first order above ₹200", 20000, flat_paise=5000, first_order_only=True),
        Coupon("SAVE10", "10% off up to ₹100 on orders above ₹400", 40000, percent=10, maximum_paise=10000),
    ]
}


def apply_coupon(db: Session, user: User, code: str, item_total: int) -> tuple[int, str]:
    """The discount in paise, or zero and the reason the code cannot be used."""
    coupon = COUPONS.get(code)
    if coupon is None:
        return 0, "This code does not exist"
    if item_total < coupon.minimum_paise:
        return 0, f"Add food worth ₹{(coupon.minimum_paise - item_total) / 100:g} more to use this code"
    if coupon.first_order_only and db.scalar(
        select(Order.id).where(Order.user_id == user.id, Order.status != "CANCELLED").limit(1)
    ):
        return 0, "This code is only for your first order"
    if coupon.percent:
        return min(item_total * coupon.percent // 100, coupon.maximum_paise), ""
    return coupon.flat_paise, ""


@router.get("")
def list_coupons():
    return [{"code": c.code, "title": c.title} for c in COUPONS.values()]
