from datetime import timedelta

import pytest

from app.coupons import today
from app.make_user import make_user

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}
COUPON = {"code": "ONCE30", "title": "30 off", "minimum_paise": 10000, "flat_paise": 3000}


def log_in(client, email):
    body = {"email": email, "password": PASSWORD}
    return {"Authorization": f"Bearer {client.post('/api/auth/login', json=body).json()['token']}"}


@pytest.fixture
def admin(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return log_in(client, "admin@example.com")


def add_to_cart(client, auth, dish):
    return client.put(f"/api/cart/items/{dish}", json={"quantity": 1}, headers=auth, params={"replace": True})


def place(client, auth, dish, coupon=""):
    add_to_cart(client, auth, dish)
    return client.post("/api/orders", json={**ADDRESS, "coupon": coupon}, headers=auth)


def offers(client, auth):
    return {c["code"]: c for c in client.get("/api/cart/coupons", headers=auth).json()}


def test_cart_lists_coupons_with_savings_and_reasons(client, auth, menu):
    add_to_cart(client, auth, menu["Margherita"])

    listed = client.get("/api/cart/coupons", headers=auth).json()

    assert [(c["code"], c["discount_paise"]) for c in listed] == [("FIRST50", 0), ("SAVE10", 0)]
    assert "Add food worth" in listed[0]["problem"]
    add_to_cart(client, auth, menu["Paneer Tikka"])
    assert offers(client, auth)["FIRST50"]["discount_paise"] == 5000


def test_one_use_per_customer(client, admin, auth, menu):
    client.post("/api/admin/coupons", json={**COUPON, "once_per_customer": True}, headers=admin)
    first = place(client, auth, menu["Margherita"], "ONCE30").json()

    assert place(client, auth, menu["Margherita"], "ONCE30").status_code == 409
    assert offers(client, auth)["ONCE30"]["problem"] == "You have already used this code"
    client.post(f"/api/orders/{first['id']}/cancel", headers=auth)
    assert place(client, auth, menu["Margherita"], "ONCE30").status_code == 201


def test_expiry_date(client, admin, auth, menu):
    past, now = str(today() - timedelta(days=1)), str(today())
    assert client.post("/api/admin/coupons", json={**COUPON, "expires_on": past}, headers=admin).status_code == 422
    client.post("/api/admin/coupons", json={**COUPON, "expires_on": now}, headers=admin)
    assert offers(client, auth)["ONCE30"]["expires_on"] == now

    details = {key: value for key, value in COUPON.items() if key != "code"}
    client.put("/api/admin/coupons/ONCE30/details", json={**details, "expires_on": past}, headers=admin)

    assert "ONCE30" not in offers(client, auth)
    assert "ONCE30" not in [c["code"] for c in client.get("/api/coupons").json()]
    add_to_cart(client, auth, menu["Margherita"])
    cart = client.get("/api/cart", params={"coupon": "ONCE30"}, headers=auth).json()
    assert cart["coupon_error"] == "This code has expired"


def test_edit_coupon_and_usage_count(client, admin, auth, menu):
    client.post("/api/admin/coupons", json=COUPON, headers=admin)
    place(client, auth, menu["Margherita"], "ONCE30")
    details = {"title": "40 off now", "minimum_paise": 10000, "flat_paise": 4000}

    edited = client.put("/api/admin/coupons/ONCE30/details", json=details, headers=admin).json()

    assert (edited["title"], edited["used"], edited["discount_given_paise"]) == ("40 off now", 1, 3000)
    assert client.put("/api/admin/coupons/NOPE/details", json=details, headers=admin).status_code == 404


def test_closed_restaurant_takes_no_orders(client, auth, menu):
    owner = log_in(client, "spice@example.com")
    add_to_cart(client, auth, menu["Paneer Tikka"])
    assert client.put("/api/owner/restaurant/open", json={"is_open": False}, headers=owner).json()["is_open"] is False

    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 409
    assert add_to_cart(client, auth, menu["Paneer Tikka"]).status_code == 409
    listed = client.get("/api/restaurants").json()["items"]
    assert [(r["name"], r["is_open"]) for r in listed] == [("Spice House", False), ("Pizza Corner", True)]
    client.put("/api/owner/restaurant/open", json={"is_open": True}, headers=owner)
    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 201


def test_timeline_records_each_step(client, auth, menu):
    owner = log_in(client, "spice@example.com")
    order = place(client, auth, menu["Paneer Tikka"]).json()
    for action in ["accept", "ready"]:
        client.post(f"/api/owner/orders/{order['id']}/{action}", headers=owner)

    history = client.get("/api/orders", headers=auth).json()["items"][0]["history"]

    assert [event["status"] for event in history] == ["Placed", "Preparing", "Ready for pickup"]
    assert all(event["at"].endswith("Z") for event in history)
