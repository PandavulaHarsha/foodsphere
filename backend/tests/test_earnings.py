import pytest
from app.make_user import make_user

PASSWORD = "test-password-1"
ADDRESS = {"address": "12 MG Road, Hyderabad", "phone": "9876543210"}
AMOUNTS = {"delivery_fee_paise": 3000, "free_delivery_from_paise": 90000, "driver_pay_paise": 5500}


def headers(client, email):
    body = {"email": email, "password": PASSWORD}
    return {"Authorization": f"Bearer {client.post('/api/auth/login', json=body).json()['token']}"}


@pytest.fixture
def boss(client):
    make_user("admin", "admin@example.com", "Boss", PASSWORD)
    return headers(client, "admin@example.com")


@pytest.fixture
def partner(client, boss):
    body = {"name": "Ramesh", "email": "driver@example.com", "password": PASSWORD, "phone": "9000011111"}
    signed = client.post("/api/auth/driver", json=body).json()
    client.post(f"/api/admin/drivers/{signed['user']['id']}/approve", headers=boss)
    return {"Authorization": f"Bearer {signed['token']}"}, signed["user"]["id"]


def deliver(client, auth, menu, partner, payment="CASH"):
    owner = headers(client, "spice@example.com")
    client.put(f"/api/cart/items/{menu['Paneer Tikka']}", json={"quantity": 1}, headers=auth)
    order = client.post("/api/orders", json={**ADDRESS, "payment_method": payment}, headers=auth).json()
    for action in ["accept", "ready"]:
        client.post(f"/api/owner/orders/{order['id']}/{action}", headers=owner)
    for action in ["claim", "pickup"]:
        client.post(f"/api/driver/orders/{order['id']}/{action}", headers=partner)
    client.post(f"/api/driver/orders/{order['id']}/deliver", json={"code": order["delivery_code"]}, headers=partner)
    return order


def report(client, partner):
    return client.get("/api/driver/earnings", headers=partner).json()


def test_new_amounts_apply_only_from_now_on(client, boss, auth, menu, partner):
    driver, _ = partner
    assert deliver(client, auth, menu, driver)["delivery_fee_paise"] == 4000

    assert client.put("/api/admin/settings", json=AMOUNTS, headers=boss).json() == AMOUNTS
    assert deliver(client, auth, menu, driver)["delivery_fee_paise"] == 3000

    result = report(client, driver)
    assert [item["earned_paise"] for item in result["items"]] == [5500, 4000]
    assert result["periods"]["all"]["earned_paise"] == 9500
    assert result["periods"]["today"] == result["periods"]["week"] == result["periods"]["month"]
    assert (len(result["days"]), result["days"][-1]["orders"]) == (7, 2)


@pytest.mark.parametrize("field, value", [("driver_pay_paise", -1), ("delivery_fee_paise", 100_001)])
def test_bad_amounts_are_refused(client, boss, field, value):
    assert client.put("/api/admin/settings", json={**AMOUNTS, field: value}, headers=boss).status_code == 422


def test_only_admin_changes_amounts(client, auth):
    assert client.put("/api/admin/settings", json=AMOUNTS, headers=auth).status_code == 403


def test_cash_stays_due_until_the_admin_receives_it(client, boss, auth, menu, partner):
    driver, driver_id = partner
    order = deliver(client, auth, menu, driver)
    deliver(client, auth, menu, driver, payment="DEMO_UPI")
    due = order["total_paise"]
    assert client.get("/api/driver/me", headers=driver).json()["cash_due_paise"] == due
    url = f"/api/admin/drivers/{driver_id}/cash-received"
    assert client.post(url, json={"amount_paise": due + 1}, headers=boss).status_code == 409

    assert client.post(url, json={"amount_paise": due}, headers=boss).json()["cash_due_paise"] == 0

    result = report(client, driver)
    assert result["cash_due_paise"] == 0
    assert [(i["cash_paise"], i["cash_settled"]) for i in result["items"]] == [(0, False), (due, True)]


def test_partners_see_only_their_own_deliveries(client, boss, auth, menu, partner):
    deliver(client, auth, menu, partner[0])
    body = {"name": "Sita", "email": "two@example.com", "password": PASSWORD, "phone": "9000022222"}
    other = {"Authorization": f"Bearer {client.post('/api/auth/driver', json=body).json()['token']}"}

    assert report(client, other)["total"] == 0
    assert client.get("/api/driver/earnings", headers=auth).status_code == 403
