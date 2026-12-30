import pytest
from sqlalchemy import select

from app import limiter
from app.database import SessionLocal
from app.make_user import make_user
from app.models import MenuItem, Restaurant
from app.seed import seed

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad"}
DISH = {"name": "Lassi", "price_paise": 8000, "is_veg": True}


def log_in(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def headers(client, email):
    return {"Authorization": f"Bearer {log_in(client, email).json()['token']}"}


@pytest.fixture
def owner(client, menu):
    make_user("owner", "owner@example.com", "Meena", PASSWORD, "Spice House")
    return headers(client, "owner@example.com")


@pytest.fixture
def admin(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return headers(client, "admin@example.com")


def order(client, auth, dish_id, **extra):
    client.put(f"/api/cart/items/{dish_id}", json={"quantity": 1}, headers=auth, params={"replace": True})
    return client.post("/api/orders", json={**ADDRESS, **extra}, headers=auth).json()


def act(client, owner, order_id, action):
    return client.post(f"/api/owner/orders/{order_id}/{action}", headers=owner)


def test_signup_always_makes_a_customer(client):
    body = {"name": "X", "email": "x@example.com", "password": PASSWORD, "role": "admin"}

    assert client.post("/api/auth/signup", json=body).json()["user"]["role"] == "customer"


@pytest.mark.parametrize("path", ["/api/cart", "/api/orders", "/api/favourites"])
def test_only_customers_use_customer_pages(client, owner, admin, path):
    assert client.get(path, headers=owner).status_code == 403
    assert client.get(path, headers=admin).status_code == 403


@pytest.mark.parametrize("path", ["/api/owner/orders", "/api/owner/menu"])
def test_only_owners_use_owner_pages(client, menu, auth, admin, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers=auth).status_code == 403
    assert client.get(path, headers=admin).status_code == 403


def test_owner_moves_an_order_to_delivered(client, menu, auth, owner):
    placed = order(client, auth, menu["Paneer Tikka"])
    assert placed["status"] == "Placed"
    waiting = client.get("/api/owner/orders", headers=owner).json()
    assert waiting["counts"] == {"new": 1, "active": 0, "past": 0}
    assert waiting["items"][0]["customer_name"] == "Ravi"

    assert act(client, owner, placed["id"], "deliver").status_code == 409
    for action, status in [("accept", "Preparing"), ("dispatch", "Out for delivery"), ("deliver", "Delivered")]:
        assert act(client, owner, placed["id"], action).json()["status"] == status
    assert client.get("/api/orders", headers=auth).json()["items"][0]["status"] == "Delivered"


def test_customer_cannot_cancel_after_the_restaurant_accepts(client, menu, auth, owner):
    placed = order(client, auth, menu["Paneer Tikka"])
    act(client, owner, placed["id"], "accept")

    assert client.post(f"/api/orders/{placed['id']}/cancel", headers=auth).status_code == 409


def test_cancelled_order_cannot_be_accepted(client, menu, auth, owner):
    placed = order(client, auth, menu["Paneer Tikka"])
    client.post(f"/api/orders/{placed['id']}/cancel", headers=auth)

    assert act(client, owner, placed["id"], "accept").status_code == 409


def test_rejected_order_keeps_the_first_order_coupon(client, menu, auth, owner):
    placed = order(client, auth, menu["Paneer Tikka"], coupon="FIRST50")

    assert act(client, owner, placed["id"], "reject").json()["status"] == "Rejected"
    assert order(client, auth, menu["Paneer Tikka"], coupon="FIRST50")["discount_paise"] == 5000


def test_owner_cannot_touch_another_restaurant(client, menu, auth, owner):
    other = order(client, auth, menu["Margherita"])

    assert act(client, owner, other["id"], "accept").status_code == 404
    assert client.put(f"/api/owner/menu/{menu['Margherita']}", json=DISH, headers=owner).status_code == 404
    assert client.get("/api/owner/orders", headers=owner).json()["total"] == 0


def test_owner_edits_the_menu_without_changing_old_orders(client, menu, auth, owner):
    order(client, auth, menu["Paneer Tikka"])
    change = {**DISH, "name": "Paneer Tikka", "price_paise": 25000, "is_available": False}

    assert client.put(f"/api/owner/menu/{menu['Paneer Tikka']}", json=change, headers=owner).status_code == 200
    assert client.get("/api/orders", headers=auth).json()["items"][0]["items"][0]["price_paise"] == 22000
    response = client.put(f"/api/cart/items/{menu['Paneer Tikka']}", json={"quantity": 1}, headers=auth)
    assert response.status_code == 409


def test_owner_adds_a_dish(client, menu, owner):
    assert client.post("/api/owner/menu", json=DISH, headers=owner).status_code == 201
    assert client.post("/api/owner/menu", json={**DISH, "name": "lassi"}, headers=owner).status_code == 409
    assert client.post("/api/owner/menu", json={**DISH, "name": "Free", "price_paise": 0}, headers=owner).status_code == 422
    assert len(client.get("/api/owner/menu", headers=owner).json()["items"]) == 3


@pytest.mark.parametrize(
    "role, email, password, restaurant",
    [
        ("owner", "new@example.com", PASSWORD, "Nowhere"),
        ("owner", "new@example.com", PASSWORD, "Spice House"),
        ("admin", "owner@example.com", PASSWORD, ""),
        ("admin", "new@example.com", "short", ""),
    ],
)
def test_make_user_refuses_bad_requests(owner, role, email, password, restaurant):
    with pytest.raises(ValueError):
        make_user(role, email, "X", password, restaurant)


def test_five_wrong_passwords_block_login(client, auth):
    for _ in range(limiter.MAX_FAILURES):
        assert log_in(client, "ravi@example.com", "wrong").status_code == 401

    assert log_in(client, "RAVI@example.com").status_code == 429


def test_a_right_password_resets_the_count(client, auth):
    for _ in range(limiter.MAX_FAILURES - 1):
        log_in(client, "ravi@example.com", "wrong")
    log_in(client, "ravi@example.com")

    assert log_in(client, "ravi@example.com", "wrong").status_code == 401
    assert log_in(client, "ravi@example.com").status_code == 200


def test_loading_sample_data_again_keeps_owner_changes():
    seed()
    with SessionLocal() as db:
        item = db.scalar(select(MenuItem).order_by(MenuItem.id).limit(1))
        item.price_paise, item_id = 12345, item.id
        db.commit()
    seed()

    with SessionLocal() as db:
        assert db.get(MenuItem, item_id).price_paise == 12345
        assert len(db.scalars(select(Restaurant)).all()) == 30
