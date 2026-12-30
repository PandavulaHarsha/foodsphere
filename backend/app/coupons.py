"""Discount codes. The admin adds them and switches them on or off."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Coupon, Order, User

router = APIRouter(prefix="/api/coupons")


def add_default_coupons(db: Session) -> None:
    """The two starting codes. A code that already exists is left alone."""
    for coupon in [
        Coupon(code="FIRST50", title="₹50 off your first order above ₹200", minimum_paise=20000,
               flat_paise=5000, first_order_only=True),
        Coupon(code="SAVE10", title="10% off up to ₹100 on orders above ₹400", minimum_paise=40000,
               percent=10, maximum_paise=10000),
    ]:
        if db.get(Coupon, coupon.code) is None:
            db.add(coupon)


def apply_coupon(db: Session, user: User, code: str, item_total: int) -> tuple[int, str]:
    """The discount in paise, or zero and the reason the code cannot be used."""
    coupon = db.get(Coupon, code)
    if coupon is None or not coupon.active:
        return 0, "This code does not exist"
    if item_total < coupon.minimum_paise:
        return 0, f"Add food worth ₹{(coupon.minimum_paise - item_total) / 100:g} more to use this code"
    if coupon.first_order_only and db.scalar(
        select(Order.id).where(Order.user_id == user.id, Order.status.not_in(["CANCELLED", "REJECTED"])).limit(1)
    ):
        return 0, "This code is only for your first order"
    if coupon.percent:
        return min(item_total * coupon.percent // 100, coupon.maximum_paise), ""
    return coupon.flat_paise, ""


@router.get("")
def list_coupons(db: Session = Depends(get_db)):
    query = select(Coupon).where(Coupon.active).order_by(Coupon.first_order_only.desc(), Coupon.code)
    return [{"code": c.code, "title": c.title} for c in db.scalars(query)]
