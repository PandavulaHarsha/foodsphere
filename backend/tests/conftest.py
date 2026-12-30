"""Tests use their own database, so they never touch the accounts you create by hand."""
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text

from app import config

test_url = make_url(config.DATABASE_URL).set(database="foodsphere_test")

admin = create_engine(config.DATABASE_URL, isolation_level="AUTOCOMMIT")
with admin.connect() as connection:
    if not connection.scalar(text("SELECT 1 FROM pg_database WHERE datname = 'foodsphere_test'")):
        connection.execute(text("CREATE DATABASE foodsphere_test"))
admin.dispose()

# Must be set before the application creates its database connection.
config.DATABASE_URL = test_url.render_as_string(hide_password=False)

from app import limiter  # noqa: E402
from app.coupons import add_default_coupons  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import MenuItem, Restaurant  # noqa: E402


@pytest.fixture(autouse=True)
def empty_tables():
    limiter.reset()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def coupons(empty_tables):
    with SessionLocal() as db:
        add_default_coupons(db)
        db.commit()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def menu():
    """Two restaurants with their dishes, returned as dish ids."""
    with SessionLocal() as db:
        ids = {}
        for restaurant_name, dishes in {
            "Spice House": [("Paneer Tikka", 22000, True), ("Chicken Biryani", 28050, False)],
            "Pizza Corner": [("Margherita", 19900, True)],
        }.items():
            restaurant = Restaurant(
                name=restaurant_name, description="Test", image_url="/x.jpg", rating=4.2, delivery_minutes=30
            )
            db.add(restaurant)
            db.flush()
            for name, price, veg in dishes:
                item = MenuItem(
                    restaurant_id=restaurant.id, name=name, price_paise=price, image_url="/x.jpg", is_veg=veg
                )
                db.add(item)
                db.flush()
                ids[name] = item.id
        db.commit()
    return ids


@pytest.fixture
def auth(client):
    """Headers for a logged-in test user."""
    response = client.post(
        "/api/auth/signup", json={"name": "Ravi", "email": "ravi@example.com", "password": "test-password-1"}
    )
    return {"Authorization": f"Bearer {response.json()['token']}"}
