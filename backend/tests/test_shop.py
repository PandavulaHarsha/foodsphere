from datetime import timedelta

import pytest
from sqlalchemy import update

from app.cart import bill
from app.database import SessionLocal
from app.models import MenuItem, Order
from app.orders import status_for

ADDRESS = {"address": "12 MG Road, Hyderabad"}


def put(client, auth, item_id, quantity, **params):
    return client.put(f"/api/cart/items/{item_id}", json={"quantity": quantity}, headers=auth, params=params)


def test_search_matches_restaurant_and_dish_names(client, menu):
    assert [r["name"] for r in client.get("/api/restaurants").json()["items"]] == ["Spice House", "Pizza Corner"]
    found = client.get("/api/restaurants", params={"q": "biryani"}).json()["items"]
    assert [(r["name"], r["matching_dishes"]) for r in found] == [("Spice House", ["Chicken Biryani"])]
    assert client.get("/api/restaurants", params={"q": "%"}).json()["items"] == []


def test_menu_and_unknown_restaurant(client, menu):
    first = client.get("/api/restaurants").json()["items"][0]["id"]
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

    assert cart["item_total_paise"] == 3 * 22000 + 28050
    assert len(cart["items"]) == 2
    cart = client.delete(f"/api/cart/items/{menu['Paneer Tikka']}", headers=auth).json()
    assert cart["item_total_paise"] == 28050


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
    assert (order["total_paise"], order["status"], order["payment_method"]) == (50200, "Placed", "DEMO_UPI")
    assert client.get("/api/cart", headers=auth).json()["items"] == []
    assert client.post("/api/orders", json=ADDRESS, headers=auth).status_code == 400


def test_old_orders_keep_their_prices(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    client.post("/api/orders", json=ADDRESS, headers=auth)
    with SessionLocal() as db:
        db.execute(update(MenuItem).values(price_paise=99900, name="Renamed"))
        db.commit()

    order = client.get("/api/orders", headers=auth).json()["items"][0]

    assert order["items"] == [{"name": "Margherita", "price_paise": 19900, "quantity": 1}]


def test_users_see_only_their_own_orders(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    client.post("/api/orders", json=ADDRESS, headers=auth)
    other = client.post(
        "/api/auth/signup", json={"name": "Meena", "email": "meena@example.com", "password": "test-password-2"}
    ).json()["token"]

    assert client.get("/api/orders", headers={"Authorization": f"Bearer {other}"}).json()["items"] == []


def test_checkout_needs_a_real_address(client, auth, menu):
    put(client, auth, menu["Margherita"], 1)
    assert client.post("/api/orders", json={"address": "   short   "}, headers=auth).status_code == 422


@pytest.mark.parametrize(
    "seconds, status",
    [(-1, "Placed"), (0, "Placed"), (59, "Placed"), (60, "Preparing"), (180, "Out for delivery"), (360, "Delivered")],
)
def test_order_status_moves_with_time(seconds, status):
    assert status_for(timedelta(seconds=seconds)) == status


@pytest.mark.parametrize(
    "item_total, expected",
    [(0, (0, 0, 0)), (19900, (4000, 995, 24895)), (49999, (4000, 2500, 56499)), (50000, (0, 2500, 52500))],
)
def test_bill(item_total, expected):
    assert bill(item_total) == expected


def order_margherita(client, auth, menu, **extra):
    put(client, auth, menu["Margherita"], 2)
    return client.post("/api/orders", json={**ADDRESS, **extra}, headers=auth)


def test_payment_choice(client, auth, menu):
    assert order_margherita(client, auth, menu, payment_method="CASH").json()["payment_method"] == "CASH"
    assert order_margherita(client, auth, menu, payment_method="REAL_CARD").status_code == 422


def test_address_is_saved_only_when_asked(client, auth, menu):
    order_margherita(client, auth, menu)
    assert client.get("/api/auth/me", headers=auth).json()["address"] == ""
    order_margherita(client, auth, menu, save_address=True)
    assert client.get("/api/auth/me", headers=auth).json()["address"] == ADDRESS["address"]


def test_profile_update(client, auth):
    response = client.put("/api/auth/me", json={"name": " New Name ", "address": "5 Lake View"}, headers=auth)

    assert (response.json()["name"], response.json()["address"]) == ("New Name", "5 Lake View")
    assert client.put("/api/auth/me", json={"name": " ", "address": ""}, headers=auth).status_code == 422
    assert client.put("/api/auth/me", json={"name": "X", "address": ""}).status_code == 401


def test_cancel_only_while_placed(client, auth, menu):
    first = order_margherita(client, auth, menu).json()["id"]
    assert client.post(f"/api/orders/{first}/cancel", headers=auth).json()["status"] == "Cancelled"
    assert client.post(f"/api/orders/{first}/cancel", headers=auth).status_code == 409

    second = order_margherita(client, auth, menu).json()["id"]
    with SessionLocal() as db:
        db.execute(update(Order).where(Order.id == second).values(created_at=Order.created_at - timedelta(minutes=2)))
        db.commit()
    assert client.post(f"/api/orders/{second}/cancel", headers=auth).status_code == 409


def test_reorder_replaces_cart_at_todays_price(client, auth, menu):
    order_id = order_margherita(client, auth, menu).json()["id"]
    put(client, auth, menu["Paneer Tikka"], 1)
    with SessionLocal() as db:
        db.execute(update(MenuItem).where(MenuItem.id == menu["Margherita"]).values(price_paise=25000))
        db.commit()

    cart = client.post(f"/api/orders/{order_id}/reorder", headers=auth).json()

    assert [(line["name"], line["quantity"]) for line in cart["items"]] == [("Margherita", 2)]
    assert cart["item_total_paise"] == 50000


def test_cannot_cancel_or_reorder_someone_elses_order(client, auth, menu):
    order_id = order_margherita(client, auth, menu).json()["id"]
    token = client.post(
        "/api/auth/signup", json={"name": "Meena", "email": "meena@example.com", "password": "test-password-2"}
    ).json()["token"]
    other = {"Authorization": f"Bearer {token}"}

    assert client.post(f"/api/orders/{order_id}/cancel", headers=other).status_code == 404
    assert client.post(f"/api/orders/{order_id}/reorder", headers=other).status_code == 404


def delivered_order(client, auth, menu):
    order_id = order_margherita(client, auth, menu).json()["id"]
    with SessionLocal() as db:
        db.execute(update(Order).where(Order.id == order_id).values(created_at=Order.created_at - timedelta(minutes=7)))
        db.commit()
    return order_id


@pytest.mark.parametrize(
    "code, quantity, discount",
    [("FIRST50", 2, 5000), ("first50", 2, 5000), ("SAVE10", 3, 5970), ("SAVE10", 6, 10000), ("SAVE10", 2, 0), ("NOPE", 2, 0)],
)
def test_coupon_discount(client, auth, menu, code, quantity, discount):
    put(client, auth, menu["Margherita"], quantity)

    cart = client.get("/api/cart", params={"coupon": code}, headers=auth).json()

    assert cart["discount_paise"] == discount
    assert bool(cart["coupon_error"]) == (discount == 0)
    assert cart["total_paise"] == bill(19900 * quantity)[2] - discount


def test_coupon_on_order_and_first_order_rule(client, auth, menu):
    order = order_margherita(client, auth, menu, coupon="FIRST50").json()
    assert (order["coupon_code"], order["discount_paise"]) == ("FIRST50", 5000)

    assert order_margherita(client, auth, menu, coupon="FIRST50").status_code == 409


def test_review_only_delivered_orders_and_only_once(client, auth, menu):
    early = order_margherita(client, auth, menu).json()["id"]
    assert client.post(f"/api/orders/{early}/review", json={"stars": 5}, headers=auth).status_code == 409

    order_id = delivered_order(client, auth, menu)
    response = client.post(f"/api/orders/{order_id}/review", json={"stars": 2, "comment": "Cold"}, headers=auth)
    assert response.json()["review_stars"] == 2
    assert client.post(f"/api/orders/{order_id}/review", json={"stars": 5}, headers=auth).status_code == 409

    pizza = client.get("/api/restaurants", params={"q": "Pizza Corner"}).json()["items"][0]
    assert pizza["rating"] == 2.0
    assert client.get(f"/api/restaurants/{pizza['id']}/reviews").json() == [
        {"author_name": "Ravi", "stars": 2, "comment": "Cold"}
    ]


@pytest.mark.parametrize("stars", [0, 6])
def test_review_rejects_bad_stars(client, auth, menu, stars):
    order_id = delivered_order(client, auth, menu)
    assert client.post(f"/api/orders/{order_id}/review", json={"stars": stars}, headers=auth).status_code == 422


def test_favourites(client, auth, menu):
    first = client.get("/api/restaurants").json()["items"][0]["id"]

    client.put(f"/api/favourites/{first}", headers=auth)
    assert client.put(f"/api/favourites/{first}", headers=auth).json() == [first]
    assert client.delete(f"/api/favourites/{first}", headers=auth).json() == []
    assert client.put("/api/favourites/999", headers=auth).status_code == 404
    assert client.get("/api/favourites").status_code == 401
