"""Password hashing and login tokens."""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from .config import SECRET_KEY, TOKEN_HOURS
from .database import get_db
from .models import User

password_hasher = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm="HS256")


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """The logged-in user, or a 401 error."""
    error = HTTPException(401, "Please log in again")
    if credentials is None:
        raise error
    try:
        payload = jwt.decode(
            credentials.credentials, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]}
        )
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise error
    if user is None:
        raise error
    return user


def require_role(role: str):
    """A dependency that lets in only logged-in users with this role."""

    def check(user: User = Depends(current_user)) -> User:
        if user.role != role:
            raise HTTPException(403, "Your account cannot use this page")
        return user

    return check


current_customer = require_role("customer")
current_owner = require_role("owner")
current_admin = require_role("admin")
current_driver = require_role("driver")


def optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """For pages anyone may see, which show a little more to a logged-in user."""
    return None if credentials is None else current_user(credentials, db)
