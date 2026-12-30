import pytest

from app import limiter
from app.database import SessionLocal
from app.make_user import make_user
from app.models import Restaurant

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}
PARTNER = {
    "name": "Kiran",
    "email": "kiran@example.com",
    "password": PASSWORD,
    "restaurant_name": "Kiran Kitchen",
    "category": "Biryani",
    "description": "Home style biryani and curries",
    "address": "4 Lake View Road, Hyderabad",
    "phone": "9876543210",
}
DISH = {"name": "Dum Biryani", "price_paise": 18000, "is_veg": False}


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.fixture
def admin(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return bearer(client.post("/api/auth/login", json={"email": "admin@example.com", "password": PASSWORD}))


@pytest.fixture
def partner(client):
    """A new restaurant owner with one dish, still waiting for approval."""
    response = client.post("/api/auth/partner", json=PARTNER)
    assert response.status_code == 201
    headers = bearer(response)
    client.post("/api/owner/menu", json=DISH, headers=headers)
    return headers


def pending(client, admin):
    return client.get("/api/admin/restaurants", headers=admin).json()["items"]


def shown(client, **params):
    return [r["name"] for r in client.get("/api/restaurants", params=params).json()["items"]]


def test_partner_signup_makes_a_pending_owner(client, admin, partner):
    assert client.get("/api/auth/me", headers=partner).json()["role"] == "owner"
    assert client.get("/api/owner/restaurant", headers=partner).json()["status"] == "pending"
    request = pending(client, admin)[0]
    assert (request["name"], request["owner_email"], request["dishes"]) == ("Kiran Kitchen", "kiran@example.com", 1)


@pytest.mark.parametrize(
    "changes, status",
    [
        ({"category": "Sushi"}, 422),
        ({"phone": "call me"}, 422),
        ({"phone": "98765432"}, 422),
        ({"restaurant_name": "  "}, 422),
        ({"restaurant_name": "spice house", "email": "other@example.com"}, 409),
        ({"email": "ravi@example.com"}, 409),
    ],
)
def test_partner_signup_rejects_bad_requests(client, menu, auth, changes, status):
    assert client.post("/api/auth/partner", json={**PARTNER, **changes}).status_code == status


def test_customers_see_a_restaurant_only_after_approval(client, admin, partner, auth):
    restaurant_id = pending(client, admin)[0]["id"]
    dish_id = client.get("/api/owner/menu", headers=partner).json()["items"][0]["id"]
    assert shown(client) == []
    assert shown(client, q="biryani") == []
    assert client.get(f"/api/restaurants/{restaurant_id}/menu").status_code == 404
    assert client.put(f"/api/cart/items/{dish_id}", json={"quantity": 1}, headers=auth).status_code == 404

    client.post(f"/api/admin/restaurants/{restaurant_id}/approve", headers=admin)

    assert shown(client) == ["Kiran Kitchen"]
    assert client.put(f"/api/cart/items/{dish_id}", json={"quantity": 2}, headers=auth).status_code == 200
    order = client.post("/api/orders", json=ADDRESS, headers=auth).json()
    assert order["status"] == "Placed"
    assert client.get("/api/owner/orders", headers=partner).json()["items"][0]["id"] == order["id"]


def test_approved_restaurant_without_dishes_is_hidden(client, admin):
    client.post("/api/auth/partner", json=PARTNER)
    client.post(f"/api/admin/restaurants/{pending(client, admin)[0]['id']}/approve", headers=admin)

    assert shown(client) == []


def test_suspending_a_restaurant_hides_it_and_blocks_checkout(client, admin, menu, auth):
    client.put(f"/api/cart/items/{menu['Margherita']}", json={"quantity": 1}, headers=auth)
    target = client.get("/api/admin/restaurants", params={"status": "approved", "q": "pizza"}, headers=admin)
    url = f"/api/admin/restaurants/{target.json()['items'][0]['id']}/reject"
    assert client.post(url, json={"reason": ""}, headers=admin).status_code == 422

    client.post(url, json={"reason": "Licence expired"}, headers=admin)

    assert shown(client) == ["Spice House"]
    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 409


def test_owner_sees_why_the_request_was_rejected(client, admin, partner):
    url = f"/api/admin/restaurants/{pending(client, admin)[0]['id']}/reject"
    client.post(url, json={"reason": "Address is incomplete"}, headers=admin)

    mine = client.get("/api/owner/restaurant", headers=partner).json()
    assert (mine["status"], mine["reject_reason"]) == ("rejected", "Address is incomplete")


@pytest.mark.parametrize("path", ["summary", "restaurants", "coupons", "orders"])
def test_only_admins_use_admin_pages(client, auth, partner, path):
    assert client.get(f"/api/admin/{path}").status_code == 401
    assert client.get(f"/api/admin/{path}", headers=auth).status_code == 403
    assert client.get(f"/api/admin/{path}", headers=partner).status_code == 403


def test_admin_gives_a_restaurant_an_owner_login(client, admin):
    with SessionLocal() as db:
        db.add(Restaurant(name="Spice House", description="Test", image_url="/x.jpg", rating=4, delivery_minutes=30))
        db.commit()
    assert shown(client) == []
    target = client.get("/api/admin/restaurants", params={"status": "approved", "q": "spice"}, headers=admin)
    url = f"/api/admin/restaurants/{target.json()['items'][0]['id']}/owner"
    owner = {"name": "Meena", "email": "meena@example.com", "password": PASSWORD}

    assert client.post(url, json=owner, headers=admin).json()["owner_email"] == "meena@example.com"
    assert client.post(url, json={**owner, "email": "two@example.com"}, headers=admin).status_code == 409


def test_new_coupon_works_until_switched_off(client, admin, menu, auth):
    coupon = {"code": "party20", "title": "20% off today", "minimum_paise": 10000, "percent": 20, "maximum_paise": 3000}
    assert client.post("/api/admin/coupons", json=coupon, headers=admin).json()["code"] == "PARTY20"
    assert client.post("/api/admin/coupons", json=coupon, headers=admin).status_code == 409
    client.put(f"/api/cart/items/{menu['Margherita']}", json={"quantity": 1}, headers=auth)

    cart = client.get("/api/cart", params={"coupon": "PARTY20"}, headers=auth).json()
    assert cart["discount_paise"] == 3000

    client.put("/api/admin/coupons/PARTY20", json={"active": False}, headers=admin)
    assert "PARTY20" not in [c["code"] for c in client.get("/api/coupons").json()]
    assert client.get("/api/cart", params={"coupon": "PARTY20"}, headers=auth).json()["discount_paise"] == 0


@pytest.mark.parametrize(
    "changes",
    [{}, {"flat_paise": 500, "percent": 10}, {"percent": 10}, {"percent": 99, "maximum_paise": 100}, {"flat_paise": 20000}],
)
def test_coupon_rules(client, admin, changes):
    base = {"code": "BAD10", "title": "Bad coupon", "minimum_paise": 10000}

    assert client.post("/api/admin/coupons", json={**base, **changes}, headers=admin).status_code == 422


def test_summary_leaves_out_cancelled_orders(client, admin, menu, auth):
    for _ in range(2):
        client.put(f"/api/cart/items/{menu['Margherita']}", json={"quantity": 1}, headers=auth)
        order = client.post("/api/orders", json=ADDRESS, headers=auth).json()
    client.post(f"/api/orders/{order['id']}/cancel", headers=auth)

    totals = client.get("/api/admin/summary", headers=admin).json()

    assert (totals["orders"], totals["order_value_paise"], totals["customers"]) == (1, order["total_paise"], 1)
    assert client.get("/api/admin/orders", headers=admin).json()["total"] == 2
