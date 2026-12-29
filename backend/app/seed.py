"""Fills the database with made-up restaurants and dishes. Safe to run again.

    python -m app.seed
"""
from sqlalchemy import select

from .database import SessionLocal
from .models import MenuItem, Restaurant

VEG, NON_VEG = True, False

# name, category, description, rating, delivery minutes, cover photo, dishes (photo, name, price in rupees, veg)
RESTAURANTS = [
    ("Tiffin Tales", "South Indian", "South Indian breakfast and filter coffee", 4.6, 25, "masala-dosa", [
        ("masala-dosa", "Masala Dosa", 110, VEG),
        ("ghee-roast-dosa", "Ghee Roast Dosa", 130, VEG),
        ("paper-dosa", "Paper Dosa", 120, VEG),
        ("plain-dosa", "Plain Dosa", 80, VEG),
        ("idli-sambar", "Idli Sambar", 70, VEG),
        ("soft-idli-platter", "Soft Idli Platter", 90, VEG),
        ("thatte-idli", "Thatte Idli", 75, VEG),
        ("filter-coffee", "Filter Coffee", 40, VEG),
    ]),
    ("Dum and Handi", "Biryani", "Biryani, kebabs and North Indian curries", 4.5, 40, "mutton-biryani", [
        ("chicken-biryani", "Chicken Biryani", 260, NON_VEG),
        ("mutton-biryani", "Mutton Biryani", 340, NON_VEG),
        ("veg-biryani", "Veg Biryani", 210, VEG),
        ("paneer-butter-masala", "Paneer Butter Masala", 230, VEG),
        ("paneer-tikka", "Paneer Tikka", 220, VEG),
        ("chicken-tikka", "Chicken Tikka", 250, NON_VEG),
        ("butter-chicken", "Butter Chicken", 290, NON_VEG),
        ("butter-naan", "Butter Naan", 50, VEG),
    ]),
    ("Crust Theory", "Pizza", "Pizza, pasta and garlic bread", 4.3, 35, "margherita-pizza", [
        ("margherita-pizza", "Margherita Pizza", 199, VEG),
        ("bbq-chicken-pizza", "BBQ Chicken Pizza", 329, NON_VEG),
        ("garden-veggie-pizza", "Garden Veggie Pizza", 259, VEG),
        ("olive-capsicum-pizza", "Olive and Capsicum Pizza", 279, VEG),
        ("garlic-bread", "Garlic Bread", 129, VEG),
        ("penne-rosa", "Penne Rosa", 219, VEG),
        ("keema-penne", "Keema Penne", 269, NON_VEG),
        ("chicken-alfredo", "Chicken Alfredo", 279, NON_VEG),
    ]),
    ("Wok Lane", "Chinese", "Indo-Chinese noodles, rice and starters", 4.2, 30, "veg-hakka-noodles", [
        ("veg-hakka-noodles", "Veg Hakka Noodles", 160, VEG),
        ("chilli-garlic-noodles", "Chilli Garlic Noodles", 170, VEG),
        ("egg-noodle-bowl", "Egg Noodle Bowl", 190, NON_VEG),
        ("veg-fried-rice", "Veg Fried Rice", 160, VEG),
        ("prawn-fried-rice", "Prawn Fried Rice", 270, NON_VEG),
        ("egg-fried-rice", "Egg Fried Rice", 180, NON_VEG),
        ("veg-spring-rolls", "Veg Spring Rolls", 140, VEG),
        ("chilli-paneer", "Chilli Paneer", 220, VEG),
    ]),
    ("Bun Yard", "Burgers", "Burgers, sandwiches, fries and shakes", 4.1, 25, "classic-cheeseburger", [
        ("classic-cheeseburger", "Classic Mutton Cheeseburger", 199, NON_VEG),
        ("smash-burger", "Double Smash Mutton Burger", 279, NON_VEG),
        ("loaded-burger", "Loaded Mutton Burger", 249, NON_VEG),
        ("herb-fries", "Herb Fries", 119, VEG),
        ("salted-fries", "Salted Fries", 99, VEG),
        ("grilled-corn-sandwich", "Grilled Corn Sandwich", 139, VEG),
        ("chicken-club-sandwich", "Chicken Club Sandwich", 189, NON_VEG),
        ("vanilla-milkshake", "Vanilla Milkshake", 129, VEG),
    ]),
    ("Sweet Orbit", "Desserts", "Indian sweets, cakes and ice cream", 4.7, 20, "chocolate-cake", [
        ("malai-jamun", "Malai Jamun", 110, VEG),
        ("mithai-box", "Assorted Mithai Box", 320, VEG),
        ("chocolate-brownie", "Chocolate Brownie", 120, VEG),
        ("berry-cheesecake", "Berry Cheesecake", 190, VEG),
        ("ice-cream-cone", "Ice Cream Waffle Cone", 90, VEG),
        ("strawberry-donuts", "Strawberry Donuts", 150, VEG),
        ("syrup-waffle", "Syrup Waffle", 160, VEG),
        ("chocolate-cake", "Chocolate Cake", 450, VEG),
    ]),
]


def image_url(photo: str) -> str:
    return f"/images/{photo}.jpg"


def seed() -> None:
    with SessionLocal() as db:
        for name, category, description, rating, minutes, cover, dishes in RESTAURANTS:
            restaurant = db.scalar(select(Restaurant).where(Restaurant.name == name))
            if restaurant is None:
                restaurant = Restaurant(name=name)
                db.add(restaurant)
            restaurant.category = category
            restaurant.description = description
            restaurant.rating = rating
            restaurant.delivery_minutes = minutes
            restaurant.image_url = image_url(cover)
            db.flush()
            existing = {
                item.name: item
                for item in db.scalars(select(MenuItem).where(MenuItem.restaurant_id == restaurant.id))
            }
            for photo, dish, rupees, veg in dishes:
                item = existing.get(dish)
                if item is None:
                    item = MenuItem(restaurant_id=restaurant.id, name=dish)
                    db.add(item)
                item.price_paise = rupees * 100
                item.is_veg = veg
                item.image_url = image_url(photo)
        db.commit()


if __name__ == "__main__":
    seed()
    print("Sample restaurants and dishes are ready.")
