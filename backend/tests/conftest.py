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

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def empty_tables():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)
