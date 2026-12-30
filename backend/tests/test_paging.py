import pytest

from app.database import SessionLocal
from conftest import give_owner
from app.models import MenuItem, Restaurant


@pytest.fixture
def many():
    """Twenty restaurants. Odd numbers are Pizza, higher numbers are faster and cheaper."""
    with SessionLocal() as db:
        for number in range(1, 21):
            restaurant = Restaurant(
                name=f"Place {number:02}",
                description="Test",
                category="Pizza" if number % 2 else "Chinese",
                image_url="/x.jpg",
                rating=(10 + number) / 10,
                delivery_minutes=60 - number,
            )
            db.add(restaurant)
            db.flush()
            give_owner(db, restaurant.id, f"owner{number}@example.com")
            db.add(
                MenuItem(
                    restaurant_id=restaurant.id,
                    name="Dish",
                    price_paise=30000 - number * 100,
                    image_url="/x.jpg",
                    is_veg=True,
                )
            )
        db.commit()


def page(client, headers=None, **params):
    return client.get("/api/restaurants", params=params, headers=headers or {}).json()


def names(result):
    return [r["name"] for r in result["items"]]


def test_pages_cover_every_restaurant_once(client, many):
    pages = [page(client, page=number) for number in (1, 2, 3)]

    assert [len(p["items"]) for p in pages] == [9, 9, 2]
    assert (pages[0]["total"], pages[0]["pages"]) == (20, 3)
    assert sum((names(p) for p in pages), []) == [f"Place {n:02}" for n in range(1, 21)]


def test_page_past_the_end_is_empty(client, many):
    assert page(client, page=4)["items"] == []


@pytest.mark.parametrize("params", [{"page": 0}, {"page": -1}, {"page": "x"}, {"page_size": 51}, {"sort": "nope"}])
def test_bad_page_requests_are_refused(client, params):
    assert client.get("/api/restaurants", params=params).status_code == 422


def test_filter_and_sort_apply_before_paging(client, many):
    result = page(client, category="Pizza", sort="price", page=2)

    assert (result["total"], result["pages"], names(result)) == (10, 2, ["Place 01"])
    assert result["categories"] == ["Pizza", "Chinese"]


@pytest.mark.parametrize("sort", ["rating", "time", "price"])
def test_sort_across_pages(client, many, sort):
    assert names(page(client, sort=sort))[0] == "Place 20"
    assert names(page(client, sort=sort, page=3))[-1] == "Place 01"


def test_favourites_filter(client, auth, many):
    last = page(client, page=3)["items"][-1]["id"]
    client.put(f"/api/favourites/{last}", headers=auth)

    assert names(page(client, auth, favourites=True)) == ["Place 20"]
    assert client.get("/api/restaurants", params={"favourites": True}).status_code == 401


def test_order_pages(client, auth, menu):
    for _ in range(7):
        client.put(f"/api/cart/items/{menu['Margherita']}", json={"quantity": 1}, headers=auth)
        client.post("/api/orders", json={"address": "12 MG Road, Hyderabad", "phone": "9876543210"}, headers=auth)

    first = client.get("/api/orders", headers=auth).json()
    second = client.get("/api/orders", params={"page": 2}, headers=auth).json()

    assert (first["total"], first["pages"], len(first["items"]), len(second["items"])) == (7, 2, 5, 2)
    assert first["items"][0]["id"] > second["items"][0]["id"]
