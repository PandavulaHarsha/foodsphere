"""Creates a restaurant owner or admin account. There is no way to do this on the website.

python -m app.make_user --role owner --email owner@example.com --name Ravi --restaurant "Spice Garden"
"""
import argparse
import getpass
import os

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from .database import SessionLocal
from .models import Restaurant, User
from .security import hash_password


def make_user(role: str, email: str, name: str, password: str, restaurant_name: str = "") -> str:
    """Returns a message saying what was created. Raises ValueError if it cannot be."""
    try:
        email = TypeAdapter(EmailStr).validate_python(email).lower()
    except ValidationError:
        raise ValueError("That is not a valid email address")
    if not 8 <= len(password) <= 128:
        raise ValueError("The password needs at least 8 characters")
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == email)):
            raise ValueError("An account with this email already exists. Use a different email.")
        restaurant = None
        if role == "owner":
            restaurant = db.scalar(select(Restaurant).where(Restaurant.name == restaurant_name))
            if restaurant is None:
                raise ValueError(f"There is no restaurant called {restaurant_name!r}")
            if db.scalar(select(User.id).where(User.restaurant_id == restaurant.id)):
                raise ValueError(f"{restaurant.name} already has an owner")
        db.add(
            User(
                name=name,
                email=email,
                password_hash=hash_password(password),
                role=role,
                restaurant_id=restaurant.id if restaurant else None,
            )
        )
        db.commit()
    return f"Created the {role} account for {email}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a restaurant owner or admin account")
    parser.add_argument("--role", choices=["owner", "admin"], required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--restaurant", default="", help="Restaurant name, for an owner")
    args = parser.parse_args()
    # Asked for here, so it does not stay in the command history.
    password = os.environ.get("NEW_USER_PASSWORD") or getpass.getpass("Password (it stays hidden): ")
    try:
        print(make_user(args.role, args.email, args.name, password, args.restaurant))
    except ValueError as problem:
        raise SystemExit(str(problem))


if __name__ == "__main__":
    main()
