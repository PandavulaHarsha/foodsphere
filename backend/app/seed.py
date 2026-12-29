"""Fills the database with made-up restaurants and dishes. Safe to run again.

    python -m app.seed
"""
from sqlalchemy import select

from .database import SessionLocal
from .models import MenuItem, Restaurant, Review

VEG, NON_VEG = True, False

DESCRIPTIONS = {
    "masala-dosa": "Crisp dosa with spiced potato, sambar and chutneys",
    "ghee-roast-dosa": "Golden dosa roasted in ghee",
    "paper-dosa": "Extra long, thin and crisp",
    "plain-dosa": "Classic dosa with chutney and sambar",
    "idli-sambar": "Steamed rice cakes with sambar",
    "soft-idli-platter": "A plate of soft idlis with chutneys",
    "thatte-idli": "Large flat idlis, Karnataka style",
    "filter-coffee": "Strong South Indian coffee with frothy milk",
    "chicken-biryani": "Spiced rice cooked with tender chicken",
    "mutton-biryani": "Slow cooked mutton layered with basmati rice",
    "veg-biryani": "Fragrant rice with vegetables and herbs",
    "paneer-butter-masala": "Paneer in a creamy tomato gravy",
    "paneer-tikka": "Chargrilled paneer with spices",
    "chicken-tikka": "Skewered chicken from the grill",
    "butter-chicken": "Chicken in a rich buttery tomato sauce",
    "butter-naan": "Soft tandoor bread brushed with butter",
    "margherita-pizza": "Tomato, mozzarella and fresh basil",
    "bbq-chicken-pizza": "Smoky chicken with onions",
    "garden-veggie-pizza": "Peppers, onions and fresh greens",
    "olive-capsicum-pizza": "Black olives, capsicum and sweet corn",
    "garlic-bread": "Toasted with garlic butter and herbs",
    "penne-rosa": "Penne in a creamy tomato sauce",
    "keema-penne": "Penne with spiced minced mutton",
    "chicken-alfredo": "Pasta and chicken in white sauce",
    "veg-hakka-noodles": "Wok tossed noodles with vegetables",
    "chilli-garlic-noodles": "Spicy noodles with garlic",
    "egg-noodle-bowl": "Noodles topped with a boiled egg",
    "veg-fried-rice": "Rice tossed with fresh vegetables",
    "prawn-fried-rice": "Fried rice with prawns and lemon",
    "egg-fried-rice": "Fried rice with scrambled egg",
    "veg-spring-rolls": "Crisp rolls with a vegetable filling",
    "chilli-paneer": "Paneer in a spicy Indo-Chinese sauce",
    "classic-cheeseburger": "Mutton patty, cheese, lettuce and tomato",
    "smash-burger": "Two smashed patties with cheese and pickles",
    "loaded-burger": "Double patty with house sauce",
    "herb-fries": "Fries with herbs and ketchup",
    "salted-fries": "Classic crisp fries",
    "grilled-corn-sandwich": "Grilled sandwich with sweet corn and cheese",
    "chicken-club-sandwich": "Layers of chicken, cheese and salad",
    "vanilla-milkshake": "Thick shake with whipped cream",
    "malai-jamun": "Soft jamuns with a cream filling",
    "mithai-box": "A box of mixed Indian sweets",
    "chocolate-brownie": "Dense, fudgy brownie",
    "berry-cheesecake": "Creamy cheesecake with berry topping",
    "ice-cream-cone": "A scoop in a crisp waffle cone",
    "strawberry-donuts": "Two donuts with strawberry glaze",
    "syrup-waffle": "Warm waffle with syrup",
    "chocolate-cake": "A whole cake with chocolate frosting",
}

BESTSELLERS = {
    "masala-dosa", "filter-coffee", "chicken-biryani", "paneer-butter-masala", "margherita-pizza", "garlic-bread",
    "veg-hakka-noodles", "chilli-paneer", "classic-cheeseburger", "salted-fries", "chocolate-brownie", "malai-jamun",
}

# Made-up reviews, so restaurants do not look empty.
SAMPLE_AUTHORS = ["Priya", "Rahul", "Sneha", "Arjun", "Kavya"]
SAMPLE_COMMENTS = [
    (5, "Loved it. Fresh and tasty."),
    (4, "Good food, well packed."),
    (5, "Will order again."),
    (4, "Nice portion for the price."),
    (3, "Tasty, but could be a bit hotter."),
]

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


# More restaurants, so the list has several pages. Each reuses dishes of the first restaurant in its category.
# name, category, description, rating, delivery minutes, cover photo, price change in rupees
MORE = [
    ("Banana Leaf Kitchen", "South Indian", "Home style tiffins all day", 4.4, 30, "idli-sambar", 10),
    ("Filter Kaapi Corner", "South Indian", "Quick dosas and strong coffee", 4.2, 20, "filter-coffee", -10),
    ("Ghee and Crisp", "South Indian", "Dosas roasted in ghee", 4.5, 35, "ghee-roast-dosa", 20),
    ("Idli Junction", "South Indian", "Steamed breakfast favourites", 4.0, 18, "soft-idli-platter", -15),
    ("Biryani Darbar", "Biryani", "Slow cooked dum biryani", 4.3, 45, "chicken-biryani", 15),
    ("The Kebab Courtyard", "Biryani", "Grills, kebabs and biryani", 4.6, 40, "chicken-tikka", 30),
    ("Nawabi Pot", "Biryani", "Rich curries and fragrant rice", 4.1, 38, "veg-biryani", -20),
    ("Tandoor Trail", "Biryani", "Tandoori starters and breads", 4.4, 32, "paneer-tikka", 10),
    ("Slice Harbour", "Pizza", "Wood fired style pizzas", 4.4, 30, "bbq-chicken-pizza", 25),
    ("Cheese Theory", "Pizza", "Loaded pizzas and pasta", 4.0, 28, "garden-veggie-pizza", -20),
    ("Little Napoli Oven", "Pizza", "Thin crust and fresh basil", 4.6, 42, "penne-rosa", 40),
    ("Crusty Corner", "Pizza", "Pocket friendly pizzas", 3.9, 24, "olive-capsicum-pizza", -30),
    ("Red Lantern Bowl", "Chinese", "Noodle and rice bowls", 4.3, 28, "chilli-garlic-noodles", 10),
    ("Noodle Harbour", "Chinese", "Street style noodles", 4.0, 22, "egg-noodle-bowl", -20),
    ("Ginger and Scallion", "Chinese", "Indo-Chinese starters", 4.5, 36, "chilli-paneer", 30),
    ("Wok and Roll", "Chinese", "Rolls, rice and quick bites", 4.1, 26, "veg-spring-rolls", -10),
    ("Patty Project", "Burgers", "Stacked burgers and fries", 4.4, 30, "smash-burger", 30),
    ("Fry Day", "Burgers", "Fries, burgers and shakes", 3.9, 20, "salted-fries", -30),
    ("Stack House", "Burgers", "Loaded burgers", 4.2, 34, "loaded-burger", 15),
    ("Toast and Shake", "Burgers", "Sandwiches and thick shakes", 4.3, 25, "grilled-corn-sandwich", -10),
    ("Mithai Mahal", "Desserts", "Indian sweets by the box", 4.6, 30, "mithai-box", 20),
    ("Scoop Story", "Desserts", "Ice cream and waffles", 4.5, 18, "ice-cream-cone", -10),
    ("The Brownie Room", "Desserts", "Brownies and cheesecakes", 4.8, 26, "chocolate-brownie", 30),
    ("Waffle Nest", "Desserts", "Waffles and donuts", 4.2, 22, "syrup-waffle", -15),
]


def all_restaurants():
    yield from RESTAURANTS
    menus = {category: dishes for _, category, *_, dishes in RESTAURANTS}
    for number, (name, category, description, rating, minutes, cover, change) in enumerate(MORE):
        dishes = menus[category]
        # Leave out two dishes, different ones each time, so menus are not identical.
        kept = [d for i, d in enumerate(dishes) if i not in (number % 8, (number + 3) % 8)]
        priced = [(photo, dish, max(30, price + change), veg) for photo, dish, price, veg in kept]
        yield name, category, description, rating, minutes, cover, priced


def image_url(photo: str) -> str:
    return f"/images/{photo}.jpg"


def seed() -> None:
    with SessionLocal() as db:
        for name, category, description, rating, minutes, cover, dishes in all_restaurants():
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
                item.description = DESCRIPTIONS[photo]
                item.is_bestseller = photo in BESTSELLERS
                item.image_url = image_url(photo)
            # Higher rated restaurants get more of the five-star samples.
            if db.scalar(select(Review.id).where(Review.restaurant_id == restaurant.id, Review.user_id.is_(None))):
                continue
            picks = [0, 2, 0, 1, 3] if rating >= 4.5 else [0, 1, 3, 2, 4]
            for author, pick in zip(SAMPLE_AUTHORS, picks):
                stars, comment = SAMPLE_COMMENTS[pick]
                db.add(
                    Review(restaurant_id=restaurant.id, author_name=f"{author} (sample)", stars=stars, comment=comment)
                )
        db.commit()


if __name__ == "__main__":
    seed()
    print("Sample restaurants and dishes are ready.")
