from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.config import SECRET_KEY
from app.database import SessionLocal
from app.models import User

ACCOUNT = {"name": "Asha", "email": "asha@example.com", "password": "correct-horse"}


def signup(client, **changes):
    return client.post("/api/auth/signup", json={**ACCOUNT, **changes})


def me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_signup_logs_the_user_in(client):
    response = signup(client)

    assert response.status_code == 201
    assert me(client, response.json()["token"]).json()["email"] == "asha@example.com"


def test_password_is_stored_only_as_a_hash(client):
    signup(client)

    with SessionLocal() as db:
        stored = db.scalar(select(User)).password_hash
    assert "correct-horse" not in stored


def test_same_email_cannot_sign_up_twice(client):
    signup(client)

    assert signup(client, email="ASHA@example.com").status_code == 409


@pytest.mark.parametrize("changes", [{"name": "   "}, {"email": "not-an-email"}, {"password": "short"}])
def test_signup_rejects_bad_input(client, changes):
    assert signup(client, **changes).status_code == 422


def test_login_with_right_password(client):
    signup(client)

    response = client.post("/api/auth/login", json={"email": "Asha@Example.com", "password": "correct-horse"})

    assert response.status_code == 200
    assert response.json()["user"]["name"] == "Asha"


@pytest.mark.parametrize(
    "email, password", [("asha@example.com", "wrong-password"), ("nobody@example.com", "correct-horse")]
)
def test_login_failure_does_not_say_which_part_was_wrong(client, email, password):
    signup(client)

    response = client.post("/api/auth/login", json={"email": email, "password": password})

    assert response.status_code == 401
    assert response.json()["detail"] == "Wrong email or password"


def test_me_needs_a_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert me(client, "rubbish").status_code == 401


def test_expired_token_is_rejected(client):
    user_id = signup(client).json()["user"]["id"]
    expired = jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, SECRET_KEY, algorithm="HS256"
    )

    assert me(client, expired).status_code == 401
