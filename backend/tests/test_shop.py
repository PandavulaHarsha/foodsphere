from datetime import timedelta

import pytest
from sqlalchemy import update

from app.database import SessionLocal
from app.models import MenuItem
from app.orders import status_for

ADDRESS = {"address": "12 MG Road, Hyderabad"}


def put(client, auth, item_id, quantity, **params):
    return client.put(f"/api/cart/items/{item_id}", json={"quantity": quantity}, headers=auth, params=params)


def test_search_matches_restaurant_and_dish_names(client, menu):
    assert [r["name"] for r in client.get("/api/restaurants").json()] == ["Spice House", "Pizza Corner"]
    found = client.get("/api/restaurants", params={"q": "biryani"}).json()
    assert [(r["name"], r["matching_dishes"]) for r in found] == [("Spice House", ["Chicken Biryani"])]
    assert client.get("/api/restaurants", params={"q": "%"}).json() == []


def test_menu_and_unknown_restaurant(client, menu):
    first = client.get("/api/restaurants").json()[0]["id"]
    assert len(client.get(f"/api/restaurants/{first}/menu").json()["items"]) == 2
    assert client.get("/api/restaurants/999/menu").status_code == 404


def test_cart_and_orders_need_login(client, menu):
    assert client.get("/api/cart").status_code == 401
    assert client.put(f"/api/cart/items/{menu['Margherita']}", json={"quantity": 1}).status_code == 401
    assert client.post("/api/orders", json=ADDRESS).status_code == 401
    assert client.get("/api/orders").status_code == 401


def test_cart_add_change_remove_and_total(client, auth, menu):
    put(client, auth, menu["Paneer Tikka"], 1)
    put(client, auth, menu["Chicken Biryani"], 1)
    cart = put(client, auth, menu["Paneer Tikka"], 3).json()

    assert cart["total_paise"] == 3 * 22000 + 28050
    assert len(cart["items"]) == 2
    cart = client.delete(f"/api/cart/items/{menu['Paneer Tikka']}", headers=auth).json()
    assert cart["total_paise"] == 28050


@pytest.mark.parametrize("quantity", [0, -1, 21, 1.5])
def test_cart_rejects_bad_quantity(client, auth, menu, quantity):
    assert put(client, auth, menu["Margherita"], quantity).status_code == 422


def test_cart_holds_one_restaurant(client, auth, menu):
    put(client, auth, menu["Paneer Tikka"], 1)

    assert put(client, auth, menu["Margherita"], 1).status_code == 409
    cart = put(client, auth, menu["Margherita"], 1, replace=True).json()
    assert [line["name"] for line in cart["items"]] == ["Margherita"]


def test_unknown_and_unavailable_dishes(client, auth, menu):
    assert put(client, auth, 999, 1).status_code == 404
    put(client, auth, menu["Margherita"], 1)
    with SessionLocal() as db:
        db.execute(update(MenuItem).values(is_available=False))
        db.commit()
    assert put(client, auth, menu["Margherita"], 2).status_code == 409
    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 409


def test_checkout_creates_order_and_empties_cart(client, auth, menu):
    put(client, auth, menu["Paneer Tikka"], 2)

    response = client.post("/api/orders", json={**ADDRESS, "total_paise": 1}, headers=auth)

    assert response.status_code == 201
    order = response.json()
    assert (order["total_paise"], order["status"], order["payment_method"]) == (44000, "Placed", "DUMMY")
    assert client.get("/api/cart", headers=auth).json()["items"] == []
    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 400


def test_old_orders_keep_their_prices(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    client.post("/api/orders", json=ADDRESS, headers=auth)
    with SessionLocal() as db:
        db.execute(update(MenuItem).values(price_paise=99900, name="Renamed"))
        db.commit()

    order = client.get("/api/orders", headers=auth).json()[0]

    assert order["items"] == [{"name": "Margherita", "price_paise": 19900, "quantity": 1}]


def test_users_see_only_their_own_orders(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    client.post("/api/orders", json=ADDRESS, headers=auth)
    other = client.post(
        "/api/auth/signup", json={"name": "Meena", "email": "meena@example.com", "password": "test-password-2"}
    ).json()["token"]

    assert client.get("/api/orders", headers={"Authorization": f"Bearer {other}"}).json() == []


def test_checkout_needs_a_real_address(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    assert client.post("/api/orders", json={"address": "   short   "}, headers=auth).status_code == 422


@pytest.mark.parametrize(
    "seconds, status",
    [(-1, "Placed"), (0, "Placed"), (59, "Placed"), (60, "Preparing"), (180, "Out for delivery"), (360, "Delivered")],
)
def test_order_status_moves_with_time(seconds, status):
    assert status_for(timedelta(seconds=seconds)) == status
