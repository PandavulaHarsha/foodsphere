"""The database tables. Money is stored in paise (100 paise = 1 rupee)."""
from datetime import date, datetime

from sqlalchemy import ForeignKey, LargeBinary, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


# Orders that never happened: they are left out of totals and do not use up a coupon.
NOT_COUNTED = ["CANCELLED", "REJECTED", "EXPIRED"]


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    address: Mapped[str] = mapped_column(String(500), server_default="")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # "customer", "owner" (runs one restaurant), "driver" or "admin".
    role: Mapped[str] = mapped_column(String(20), server_default="customer")
    restaurant_id: Mapped[int | None] = mapped_column(ForeignKey("restaurants.id"), unique=True)
    # "owner" is a restaurant, "driver" a delivery partner. A driver starts as "pending".
    phone: Mapped[str] = mapped_column(String(20), server_default="")
    status: Mapped[str] = mapped_column(String(20), server_default="approved")
    # A delivery partner switches this off when not working.
    is_online: Mapped[bool] = mapped_column(default=True, server_default="true")
    vehicle_number: Mapped[str] = mapped_column(String(20), server_default="")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(String(500))
    category: Mapped[str] = mapped_column(String(50), server_default="")
    image_url: Mapped[str] = mapped_column(String(500))
    rating: Mapped[float]
    delivery_minutes: Mapped[int]
    # "pending" until an admin decides, then "approved" or "rejected".
    status: Mapped[str] = mapped_column(String(20), server_default="approved")
    reject_reason: Mapped[str] = mapped_column(String(300), server_default="")
    address: Mapped[str] = mapped_column(String(500), server_default="")
    phone: Mapped[str] = mapped_column(String(20), server_default="")
    # The owner switches this off outside opening hours.
    is_open: Mapped[bool] = mapped_column(default=True, server_default="true")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    price_paise: Mapped[int]
    image_url: Mapped[str] = mapped_column(String(500))
    is_veg: Mapped[bool]
    description: Mapped[str] = mapped_column(String(300), server_default="")
    is_bestseller: Mapped[bool] = mapped_column(server_default="false")
    is_available: Mapped[bool] = mapped_column(default=True)
    # The heading it is listed under on the menu.
    section: Mapped[str] = mapped_column(String(30), default="Main course", server_default="Main course")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "menu_item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id"))
    quantity: Mapped[int]


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    item_total_paise: Mapped[int] = mapped_column(server_default="0")
    delivery_fee_paise: Mapped[int] = mapped_column(server_default="0")
    tax_paise: Mapped[int] = mapped_column(server_default="0")
    total_paise: Mapped[int]
    coupon_code: Mapped[str] = mapped_column(String(20), server_default="")
    discount_paise: Mapped[int] = mapped_column(server_default="0")
    status: Mapped[str] = mapped_column(String(30))
    address: Mapped[str] = mapped_column(String(500))
    driver_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    # The customer tells this to the driver, to show the food really arrived.
    delivery_code: Mapped[str] = mapped_column(String(4), server_default="")
    customer_phone: Mapped[str] = mapped_column(String(10), server_default="")
    instructions: Mapped[str] = mapped_column(String(200), server_default="")
    # How long the restaurant said the food would take.
    prep_minutes: Mapped[int | None]
    driver_stars: Mapped[int | None]
    # What the partner earned, fixed at delivery so a later change does not rewrite it.
    driver_pay_paise: Mapped[int] = mapped_column(default=0, server_default="0")
    # True once the partner has handed the cash to the company.
    cash_settled: Mapped[bool] = mapped_column(default=False, server_default="false")
    payment_method: Mapped[str] = mapped_column(String(20), default="DUMMY")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id"))
    name: Mapped[str] = mapped_column(String(100))
    price_paise: Mapped[int]
    quantity: Mapped[int]


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    # Both are empty for the made-up sample reviews.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), unique=True)
    author_name: Mapped[str] = mapped_column(String(100))
    stars: Mapped[int]
    comment: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Favourite(Base):
    __tablename__ = "favourites"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), primary_key=True)


class Coupon(Base):
    __tablename__ = "coupons"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    minimum_paise: Mapped[int]
    # Either a fixed amount off, or a percentage with an upper limit.
    flat_paise: Mapped[int] = mapped_column(default=0)
    percent: Mapped[int] = mapped_column(default=0)
    maximum_paise: Mapped[int] = mapped_column(default=0)
    first_order_only: Mapped[bool] = mapped_column(default=False)
    active: Mapped[bool] = mapped_column(default=True)
    once_per_customer: Mapped[bool] = mapped_column(default=False, server_default="false")
    # The last day the code works. Empty means it does not expire.
    expires_on: Mapped[date | None]


class Photo(Base):
    """An uploaded picture, already resized and saved as JPEG."""

    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)


class OrderEvent(Base):
    """When an order reached each status, for the tracking timeline."""

    __tablename__ = "order_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Address(Base):
    """A delivery address the customer saved under a name."""

    __tablename__ = "addresses"
    __table_args__ = (UniqueConstraint("user_id", "label"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(String(500))


class DriverSkip(Base):
    """An order a delivery partner chose not to take. Others still see it."""

    __tablename__ = "driver_skips"

    driver_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)


class Settings(Base):
    """The amounts the admin can change. There is only one row."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    delivery_fee_paise: Mapped[int] = mapped_column(default=4000)
    free_delivery_from_paise: Mapped[int] = mapped_column(default=50000)
    driver_pay_paise: Mapped[int] = mapped_column(default=4000)
