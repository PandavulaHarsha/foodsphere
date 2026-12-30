import pytest

from app.make_user import make_user

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}


def log_in(client, email):
    body = {"email": email, "password": PASSWORD}
    return {"Authorization": f"Bearer {client.post('/api/auth/login', json=body).json()['token']}"}


@pytest.fixture
def owner(client, menu):
    return log_in(client, "spice@example.com")


@pytest.fixture
def driver(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    body = {"name": "Ramesh", "email": "driver@example.com", "password": PASSWORD, "phone": "9000011111"}
    signed = client.post("/api/auth/driver", json=body).json()
    client.post(f"/api/admin/drivers/{signed['user']['id']}/approve", headers=log_in(client, "admin@example.com"))
    return {"Authorization": f"Bearer {signed['token']}"}


def place(client, auth, menu, **extra):
    client.put(f"/api/cart/items/{menu['Paneer Tikka']}", json={"quantity": 2}, headers=auth)
    return client.post("/api/orders", json={**ADDRESS, **extra}, headers=auth)


def ready(client, owner, order):
    for action in ["accept", "ready"]:
        client.post(f"/api/owner/orders/{order['id']}/{action}", headers=owner)


@pytest.mark.parametrize("phone", ["", "123", "98765 43210"])
def test_checkout_needs_a_ten_digit_phone(client, auth, menu, phone):
    assert place(client, auth, menu, phone=phone).status_code == 422


def test_partner_sees_phone_and_instructions_after_taking_the_order(client, auth, menu, owner, driver):
    order = place(client, auth, menu, instructions="Ring the bell").json()
    ready(client, owner, order)

    listed = client.get("/api/driver/orders", headers=driver).json()["items"][0]
    assert (listed["customer_phone"], listed["instructions"]) == ("", "Ring the bell")
    taken = client.post(f"/api/driver/orders/{order['id']}/claim", headers=driver).json()
    assert taken["customer_phone"] == "9876543210"


def test_offline_partner_gets_no_orders(client, auth, menu, owner, driver):
    order = place(client, auth, menu).json()
    ready(client, owner, order)
    client.put("/api/driver/online", json={"is_online": False}, headers=driver)

    assert client.get("/api/driver/orders", headers=driver).json()["counts"]["available"] == 0
    assert client.post(f"/api/driver/orders/{order['id']}/claim", headers=driver).status_code == 409


def test_earnings_cash_and_partner_rating(client, auth, menu, owner, driver):
    order = place(client, auth, menu, payment_method="CASH").json()
    ready(client, owner, order)
    for action in ["claim", "pickup"]:
        client.post(f"/api/driver/orders/{order['id']}/{action}", headers=driver)
    client.post(f"/api/driver/orders/{order['id']}/deliver", json={"code": order["delivery_code"]}, headers=driver)
    client.post(f"/api/orders/{order['id']}/review", json={"stars": 5, "driver_stars": 4}, headers=auth)

    me = client.get("/api/driver/me", headers=driver).json()

    expected = {"deliveries": 1, "earned_paise": 4000, "cash_paise": order["total_paise"]}
    assert (me["today"], me["total"], me["rating"]) == (expected, expected, 4.0)


@pytest.mark.parametrize("body, minutes", [(None, 20), ({"prep_minutes": 35}, 35)])
def test_preparation_time(client, auth, menu, owner, body, minutes):
    order = place(client, auth, menu).json()

    client.post(f"/api/owner/orders/{order['id']}/accept", json=body, headers=owner)

    assert client.get(f"/api/orders/{order['id']}", headers=auth).json()["prep_minutes"] == minutes


def test_saved_addresses(client, auth, menu):
    place(client, auth, menu, save_address=True)
    place(client, auth, menu, save_address=True, address_label="Office", address="Tower B, Hitech City")
    place(client, auth, menu, save_address=True, address="14 MG Road, Hyderabad")

    listed = client.get("/api/addresses", headers=auth).json()

    assert [(a["label"], a["address"]) for a in listed] == [
        ("Home", "14 MG Road, Hyderabad"),
        ("Office", "Tower B, Hitech City"),
    ]
    assert client.get("/api/auth/me", headers=auth).json()["phone"] == "9876543210"
    other = {"name": "Meena", "email": "meena@example.com", "password": PASSWORD}
    token = client.post("/api/auth/signup", json=other).json()["token"]
    url = f"/api/addresses/{listed[0]['id']}"
    assert client.delete(url, headers={"Authorization": f"Bearer {token}"}).status_code == 404
    assert len(client.delete(url, headers=auth).json()) == 1


def test_sales_leave_out_rejected_orders(client, auth, menu, owner):
    place(client, auth, menu)
    rejected = place(client, auth, menu).json()
    client.post(f"/api/owner/orders/{rejected['id']}/reject", headers=owner)

    mine = client.get("/api/owner/sales", headers=owner).json()

    assert (len(mine["days"]), mine["days"][-1]["orders"]) == (7, 1)
    assert mine["top_dishes"] == [{"name": "Paneer Tikka", "quantity": 2}]
    assert client.get("/api/owner/sales", headers=auth).status_code == 403


def test_menu_sections(client, menu, owner):
    dish = {"name": "Lassi", "price_paise": 8000, "is_veg": True, "section": "Drinks"}
    assert client.post("/api/owner/menu", json=dish, headers=owner).json()["section"] == "Drinks"
    assert client.post("/api/owner/menu", json={**dish, "name": "X", "section": "Snacks"}, headers=owner).status_code == 422
