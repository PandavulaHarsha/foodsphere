from datetime import timedelta

from sqlalchemy import update

from app.database import SessionLocal
from app.make_user import make_user
from app.models import Order, OrderEvent

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}


def log_in(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def headers(client, email):
    return {"Authorization": f"Bearer {log_in(client, email).json()['token']}"}


def admin(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return headers(client, "admin@example.com")


def driver(client, boss, email="driver@example.com"):
    body = {"name": "Ramesh", "email": email, "password": PASSWORD, "phone": "9000011111"}
    signed = client.post("/api/auth/driver", json=body).json()
    client.post(f"/api/admin/drivers/{signed['user']['id']}/approve", headers=boss)
    return {"Authorization": f"Bearer {signed['token']}"}


def place(client, auth, menu, **extra):
    client.put(f"/api/cart/items/{menu['Paneer Tikka']}", json={"quantity": 1}, headers=auth)
    return client.post("/api/orders", json={**ADDRESS, **extra}, headers=auth).json()


def make_older(model, column, order_id, minutes):
    with SessionLocal() as db:
        key = Order.id if model is Order else OrderEvent.order_id
        db.execute(update(model).where(key == order_id).values({column: column - timedelta(minutes=minutes)}))
        db.commit()


def test_unanswered_order_is_cancelled_after_five_minutes(client, auth, menu):
    owner = headers(client, "spice@example.com")
    order = place(client, auth, menu, coupon="FIRST50")
    make_older(Order, Order.created_at, order["id"], 4)
    assert client.get("/api/owner/orders", headers=owner).json()["counts"]["new"] == 1
    make_older(Order, Order.created_at, order["id"], 2)

    assert client.post(f"/api/owner/orders/{order['id']}/accept", headers=owner).status_code == 409
    assert client.get("/api/owner/orders", headers=owner).json()["counts"] == {"new": 0, "active": 0, "past": 1}
    mine = client.get("/api/orders", headers=auth).json()["items"][0]
    assert (mine["status"], mine["delivery_code"]) == ("Not answered", "")
    assert place(client, auth, menu, coupon="FIRST50")["discount_paise"] == 5000


def ready_order(client, auth, menu):
    owner = headers(client, "spice@example.com")
    order = place(client, auth, menu)
    for action in ["accept", "ready"]:
        client.post(f"/api/owner/orders/{order['id']}/{action}", headers=owner)
    return order


def waiting(client, partner):
    return client.get("/api/driver/orders", headers=partner).json()["counts"]["available"]


def test_skipped_order_stays_for_other_partners(client, auth, menu):
    boss = admin(client)
    first, second = driver(client, boss), driver(client, boss, "second@example.com")
    order = ready_order(client, auth, menu)

    assert client.post(f"/api/driver/orders/{order['id']}/skip", headers=first).status_code == 204

    assert (waiting(client, first), waiting(client, second)) == (0, 1)


def test_admin_is_warned_about_food_nobody_has_taken(client, auth, menu):
    boss = admin(client)
    order = ready_order(client, auth, menu)
    assert client.get("/api/admin/summary", headers=boss).json()["stuck_orders"] == []

    make_older(OrderEvent, OrderEvent.created_at, order["id"], 11)

    assert client.get("/api/admin/summary", headers=boss).json()["stuck_orders"] == [order["id"]]


def test_partner_edits_their_details(client):
    partner = driver(client, admin(client))
    body = {"name": "Ramesh K", "phone": "9111122222", "vehicle_number": "ts09ab1234"}

    saved = client.put("/api/driver/me", json=body, headers=partner).json()

    assert (saved["name"], saved["phone"], saved["vehicle_number"]) == ("Ramesh K", "9111122222", "TS09AB1234")
    assert client.put("/api/driver/me", json={**body, "phone": "123"}, headers=partner).status_code == 422


def test_password_change_needs_the_current_one(client, auth):
    wrong = {"current_password": "nope", "new_password": "another-password"}
    assert client.put("/api/auth/password", json=wrong, headers=auth).status_code == 409

    right = {**wrong, "current_password": PASSWORD}
    assert client.put("/api/auth/password", json=right, headers=auth).status_code == 204

    assert log_in(client, "ravi@example.com").status_code == 401
    assert log_in(client, "ravi@example.com", "another-password").status_code == 200
