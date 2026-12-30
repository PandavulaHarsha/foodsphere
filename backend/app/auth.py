"""Sign up, log in and "who am I"."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import limiter
from .database import get_db
from .models import Restaurant, User
from .photos import NO_PHOTO
from .security import create_token, current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth")


class SignupRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    address: str
    role: str
    phone: str


class ProfileUpdate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    address: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


def user_out(user: User) -> UserOut:
    return UserOut(id=user.id, name=user.name, email=user.email, address=user.address, role=user.role, phone=user.phone)


class TokenOut(BaseModel):
    token: str
    user: UserOut


def token_response(user: User) -> TokenOut:
    return TokenOut(token=create_token(user.id), user=user_out(user))


@router.post("/signup", response_model=TokenOut, status_code=201)
def signup(data: SignupRequest, db: Session = Depends(get_db)):
    user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    return token_response(user)


Text = Annotated[str, StringConstraints(strip_whitespace=True)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{10}$")]
CATEGORIES = ["South Indian", "Biryani", "Pizza", "Chinese", "Burgers", "Desserts"]


class DriverRequest(SignupRequest):
    phone: Phone


@router.post("/driver", response_model=TokenOut, status_code=201)
def driver_signup(data: DriverRequest, db: Session = Depends(get_db)):
    """A delivery partner signs up and can take orders once an admin approves."""
    user = User(
        name=data.name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        phone=data.phone,
        role="driver",
        status="pending",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    return token_response(user)


class PartnerRequest(SignupRequest):
    restaurant_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    category: Text
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]
    phone: Phone


@router.post("/partner", response_model=TokenOut, status_code=201)
def partner_signup(data: PartnerRequest, db: Session = Depends(get_db)):
    """A restaurant owner signs up. Customers do not see the restaurant until an admin approves it."""
    if data.category not in CATEGORIES:
        raise HTTPException(422, "Please choose a category from the list")
    if db.scalar(select(User.id).where(User.email == data.email.lower())):
        raise HTTPException(409, "An account with this email already exists")
    if db.scalar(select(Restaurant.id).where(func.lower(Restaurant.name) == data.restaurant_name.lower())):
        raise HTTPException(409, "A restaurant with this name is already registered")
    restaurant = Restaurant(
        name=data.restaurant_name,
        category=data.category,
        description=data.description,
        address=data.address,
        phone=data.phone,
        image_url=NO_PHOTO,
        rating=0,
        delivery_minutes=30,
        status="pending",
    )
    try:
        db.add(restaurant)
        db.flush()
        user = User(
            name=data.name,
            email=data.email.lower(),
            password_hash=hash_password(data.password),
            role="owner",
            restaurant_id=restaurant.id,
        )
        db.add(user)
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email or restaurant name was just taken")
    return token_response(user)


@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    email = data.email.lower()
    limiter.check(email)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(data.password, user.password_hash):
        limiter.record_failure(email)
        raise HTTPException(401, "Wrong email or password")
    limiter.clear(email)
    return token_response(user)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.put("/password", status_code=204)
def change_password(data: PasswordChange, user: User = Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(user.email)
    if not verify_password(data.current_password, user.password_hash):
        limiter.record_failure(user.email)
        raise HTTPException(409, "Your current password is not right")
    user.password_hash = hash_password(data.new_password)
    db.commit()


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.put("/me", response_model=UserOut)
def update_me(data: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.name = data.name
    user.address = data.address
    db.commit()
    return user_out(user)
