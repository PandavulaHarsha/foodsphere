"""Adds the starting coupons. Safe to run again. Restaurants are added by their owners.

    python -m app.seed
"""
from .coupons import add_default_coupons
from .database import SessionLocal


def seed() -> None:
    with SessionLocal() as db:
        add_default_coupons(db)
        db.commit()


if __name__ == "__main__":
    seed()
    print("Starting coupons are ready.")
