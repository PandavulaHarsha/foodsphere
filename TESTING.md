# Testing checklist

Start the app as described in README.md, then open http://localhost:5173.
Use made-up details and a password you do not use anywhere else.

| # | Steps | Expected result | Pass/Fail |
|---|---|---|---|
| 1 | Create an account | Restaurant list appears with your name at the top | |
| 2 | Sign up again with the same email | "An account with this email already exists" | |
| 3 | Sign up with a 5-character password | The form refuses it | |
| 4 | Log out, log in with a wrong password | "Wrong email or password" | |
| 5 | Log in, then refresh the page | Still logged in | |
| 6 | Search "dosa", then "zzz" | Tiffin Tales only, then "Nothing matches" | |
| 7 | Open a restaurant, tick "Veg only" | Only veg dishes remain | |
| 8 | Add two dishes, press + and - | Cart count and quantity follow | |
| 9 | Press - on a dish with quantity 1 | The dish leaves the cart | |
| 10 | Open the cart | Each line and the total add up | |
| 11 | Add a dish from a second restaurant, choose "Keep my cart" | Cart unchanged | |
| 12 | Repeat and choose "Empty and add" | Cart holds only the new dish | |
| 13 | Checkout with an empty or very short address | The form refuses it | |
| 14 | Enter an address and press "Demo payment" | Order appears in My Orders, cart is empty | |
| 15 | Keep My Orders open for 6 minutes | Placed, Preparing, Out for delivery, Delivered | |
| 16 | Log in as a second new user | No orders and an empty cart | |
| 17 | Open on a narrow window or phone | No sideways scrolling | |
| 18 | Stop the database (`docker stop foodsphere-db`), use the app, start it again | An error message, no blank page, then it works again | |
