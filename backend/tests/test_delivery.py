import io

import pytest
from PIL import Image

from app import limiter
from app.make_user import make_user

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


def log_in(client, email):
    return bearer(client.post("/api/auth/login", json={"email": email, "password": PASSWORD}))


def sign_up_driver(client, email):
    body = {"name": "Ramesh", "email": email, "password": PASSWORD, "phone": "9876500000"}
    response = client.post("/api/auth/driver", json=body)
    assert response.status_code == 201
    return bearer(response), response.json()["user"]["id"]


@pytest.fixture
def admin(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return log_in(client, "admin@example.com")


def approved_driver(client, admin, email="driver@example.com"):
    headers, driver_id = sign_up_driver(client, email)
    client.post(f"/api/admin/drivers/{driver_id}/approve", headers=admin)
    return headers, driver_id


def ready_order(client, auth, menu):
    owner = log_in(client, "spice@example.com")
    client.put(f"/api/cart/items/{menu['Paneer Tikka']}", json={"quantity": 1}, headers=auth)
    order = client.post("/api/orders", json=ADDRESS, headers=auth).json()
    for action in ["accept", "ready"]:
        client.post(f"/api/owner/orders/{order['id']}/{action}", headers=owner)
    return order


def step(client, driver, order, action, **body):
    return client.post(f"/api/driver/orders/{order['id']}/{action}", json=body or None, headers=driver)


def test_new_driver_waits_for_approval(client, admin):
    headers, _ = sign_up_driver(client, "driver@example.com")

    assert client.get("/api/driver/me", headers=headers).json()["status"] == "pending"
    assert client.get("/api/driver/orders", headers=headers).status_code == 403
    assert client.get("/api/admin/summary", headers=admin).json()["drivers"]["pending"] == 1


@pytest.mark.parametrize("phone", ["987654321", "98765432100", "98765 43210", "+919876543210", "abcdefghij"])
def test_phone_must_be_ten_digits(client, phone):
    body = {"name": "Ramesh", "email": "driver@example.com", "password": PASSWORD, "phone": phone}

    assert client.post("/api/auth/driver", json=body).status_code == 422


def test_full_delivery_with_the_customers_code(client, admin, auth, menu):
    driver, _ = approved_driver(client, admin)
    order = ready_order(client, auth, menu)
    listed = client.get("/api/driver/orders", headers=driver).json()["items"][0]
    assert listed["delivery_code"] == ""
    assert len(order["delivery_code"]) == 4

    assert step(client, driver, order, "claim").status_code == 200
    mine = client.get("/api/orders", headers=auth).json()["items"][0]
    assert (mine["driver_name"], mine["driver_phone"]) == ("Ramesh", "9876500000")
    assert step(client, driver, order, "deliver", code=order["delivery_code"]).status_code == 409
    assert step(client, driver, order, "pickup").json()["status"] == "Out for delivery"
    wrong = "0000" if order["delivery_code"] != "0000" else "1111"
    assert step(client, driver, order, "deliver", code=wrong).status_code == 409
    assert step(client, driver, order, "deliver", code=order["delivery_code"]).json()["status"] == "Delivered"


def test_only_one_driver_gets_an_order(client, admin, auth, menu):
    first, _ = approved_driver(client, admin)
    second, _ = approved_driver(client, admin, "second@example.com")
    order = ready_order(client, auth, menu)
    step(client, first, order, "claim")

    assert step(client, second, order, "claim").status_code == 409
    assert step(client, second, order, "pickup").status_code == 404


def test_guessing_the_code_is_blocked(client, admin, auth, menu):
    driver, _ = approved_driver(client, admin)
    order = ready_order(client, auth, menu)
    step(client, driver, order, "claim")
    step(client, driver, order, "pickup")
    wrong = "0000" if order["delivery_code"] != "0000" else "1111"
    for _ in range(limiter.MAX_FAILURES):
        step(client, driver, order, "deliver", code=wrong)

    assert step(client, driver, order, "deliver", code=order["delivery_code"]).status_code == 429


def test_removing_a_driver_frees_their_order(client, admin, auth, menu):
    driver, driver_id = approved_driver(client, admin)
    order = ready_order(client, auth, menu)
    step(client, driver, order, "claim")
    step(client, driver, order, "pickup")

    client.post(f"/api/admin/drivers/{driver_id}/reject", headers=admin)

    assert client.get("/api/driver/orders", headers=driver).status_code == 403
    mine = client.get("/api/orders", headers=auth).json()["items"][0]
    assert (mine["status"], mine["driver_name"]) == ("Ready for pickup", "")


def test_customers_cannot_use_driver_pages(client, auth):
    assert client.get("/api/driver/orders", headers=auth).status_code == 403


def picture(kind="PNG", size=(2000, 1500)):
    data = io.BytesIO()
    Image.new("RGB", size, "red").save(data, kind)
    return data.getvalue()


def upload(client, owner, url, data, name="x.png"):
    return client.post(url, files={"file": (name, data)}, headers=owner)


def test_dish_photo_is_resized_and_shown(client, menu):
    owner = log_in(client, "spice@example.com")
    url = f"/api/owner/menu/{menu['Paneer Tikka']}/photo"
    first = upload(client, owner, url, picture()).json()["image_url"]

    shown = client.get(first)
    assert shown.headers["content-type"] == "image/jpeg"
    assert Image.open(io.BytesIO(shown.content)).size == (1000, 750)

    second = upload(client, owner, url, picture("WEBP", (10, 10))).json()["image_url"]
    assert second != first
    assert client.get(first).status_code == 404


def test_restaurant_cover_photo(client, menu):
    owner = log_in(client, "spice@example.com")

    saved = upload(client, owner, "/api/owner/restaurant/photo", picture("JPEG", (50, 50))).json()

    assert client.get(saved["image_url"]).status_code == 200


@pytest.mark.parametrize(
    "data, status", [(b"<script>alert(1)</script>", 422), (b"GIF89a" + b"0" * 20, 422), (b"0" * (5 * 1024 * 1024 + 1), 413)]
)
def test_bad_uploads_are_refused(client, menu, data, status):
    owner = log_in(client, "spice@example.com")

    assert upload(client, owner, f"/api/owner/menu/{menu['Paneer Tikka']}/photo", data).status_code == status


def test_owner_cannot_change_another_restaurants_photo(client, menu, auth):
    owner = log_in(client, "spice@example.com")
    url = f"/api/owner/menu/{menu['Margherita']}/photo"

    assert upload(client, owner, url, picture(size=(10, 10))).status_code == 404
    assert upload(client, auth, url, picture(size=(10, 10))).status_code == 403
