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
| 6 | Search "dosa", then "zzz" | South Indian restaurants with the dishes they serve, then "Nothing matches your search" | |
| 7 | Open a restaurant, tick "Veg only" | Only veg dishes remain | |
| 8 | Add two dishes, press + and - | Cart count and quantity follow | |
| 9 | Press - on a dish with quantity 1 | The dish leaves the cart | |
| 10 | Open the cart | Each line and the total add up | |
| 11 | Add a dish from a second restaurant, choose "Keep my cart" | Cart unchanged | |
| 12 | Repeat and choose "Empty and add" | Cart holds only the new dish | |
| 13 | Checkout with an empty or very short address | The form refuses it | |
| 14 | Enter an address and press "Place order" | Order appears in My Orders, cart is empty | |
| 15 | Keep My Orders open while the restaurant and delivery partner work on the order | Status follows their clicks: Placed, Preparing, Ready for pickup, Out for delivery, Delivered | |
| 16 | Log in as a second new user | No orders and an empty cart | |
| 17 | Open on a narrow window or phone | No sideways scrolling | |
| 18 | Stop the database (`docker stop foodsphere-db`), use the app, start it again | An error message, no blank page, then it works again | |
| 19 | Tap the "Pizza" picture, then tap it again | Only pizza restaurants, then every restaurant | |
| 20 | Sort by rating, delivery time and price | The order of restaurants matches the choice | |
| 21 | Check the bill with items under Rs 500, then Rs 500 or more | Delivery Rs 40, then Free; tax is 5% of the item total | |
| 22 | Order with each payment choice | My Orders shows the chosen one | |
| 23 | Cancel an order before the restaurant accepts it (two presses) | Status shows "Cancelled" | |
| 24 | Let the restaurant accept, then look at the order | "Cancel order" is gone | |
| 25 | Press "Reorder" with other food in the cart | Asks "Replace my cart?", then shows the old dishes | |
| 26 | Place an order with "Save this address" ticked, then checkout again | The address is already filled in | |
| 27 | Change name and address on the profile page | A "Your profile is saved" message, and the new name appears at the top | |
| 28 | Tap the FIRST50 banner, add food worth Rs 200 or more, open the cart | Rs 50 is taken off | |
| 29 | Apply FIRST50 after you already have an order | "This code is only for your first order" | |
| 30 | Apply SAVE10 below Rs 400, then add more food | Says how much more is needed, then takes 10% off (at most Rs 100) | |
| 31 | Apply a made-up code | "This code does not exist" | |
| 32 | Heart two restaurants, tap "Favourites", refresh and tap it again | Only those two, and they are still hearted | |
| 33 | Open a menu | Dishes have descriptions, some say "Bestseller", reviews are below | |
| 34 | After an order shows "Delivered", rate it with a comment | "You rated this", and your review is on the restaurant page | |
| 35 | Look at an order you already rated | No second rating form | |
| 36 | With more than 9 restaurants approved, use the page buttons | 9 on each page, with none repeated | |
| 37 | On page 1 check "Previous"; on page 4 check "Next" | Each is greyed out |  |
| 38 | Go to page 3, open a restaurant, press the browser Back button | Page 3 again |  |
| 39 | On page 3, choose a category or search | Results start from page 1 |  |
| 40 | Sort by rating or price and go through the pages | The order continues correctly from page to page |  |
| 41 | Heart a restaurant on page 4, tap "Favourites" | It is listed |  |
| 42 | Place 6 or more orders, open My Orders | 5 on the first page, the rest on the next |  |
| 43 | Add, change and remove a dish | A short message appears each time and fades after 3 seconds | |
| 44 | Place and cancel an order, heart a restaurant, save the profile, log out and in | A matching message each time | |
| 45 | As a new user open Cart, My Orders and Favourites | Each explains it is empty and offers a next step | |
| 46 | Search "zzz" | "No restaurants found" with a button to clear the search | |
| 47 | Stop the database, then press "Add" | A red error message, not a blank page | |

## Restaurant, delivery and admin

Restaurants are no longer pre-filled, so do cases 48 to 50 first.

| # | Steps | Expected | Result |
|---|---|---|---|
| 48 | Register at "Partner with us" | "Waiting for approval" is shown | |
| 49 | As the owner, add a dish with a photo | The dish shows your photo; customers do not see the restaurant yet | |
| 50 | As admin, approve the restaurant | Customers see it, marked "New" | |
| 51 | Add a dish without a photo | It shows "No photo yet" | |
| 52 | Upload a file that is not a picture, or over 5 MB | A clear message, and the old photo stays | |
| 53 | Register at "Deliver with us" and look before approval | No orders are shown | |
| 54 | As admin, approve the delivery partner | The order tabs appear for them | |
| 55 | Restaurant accepts an order and presses "Food is ready" | It appears under Available for delivery partners | |
| 56 | Delivery partner takes it and picks it up | Customer sees their name, phone and "Out for delivery" | |
| 57 | Enter a wrong delivery code, then the right one | Wrong code is refused; right code shows "Delivered" | |
| 58 | Type `/admin` while logged in as a customer | You are sent back to the home page | |
| 59 | On either registration form, type letters or more than 10 digits in Phone, then try 9 digits | Only 10 digits can be typed; 9 digits is refused | |
| 60 | In the cart, open "View all coupons" and press Apply on one | The list closes, the button shows "✓ Applied" and the bill shows the discount | |
| 61 | Add a coupon with "Each customer can use it once", order with it, then try again | The second time says you have already used it | |
| 62 | Add a coupon with yesterday as the last valid day | It is refused | |
| 63 | Edit a coupon's message and amount | Customers see the new message and discount | |
| 64 | Restaurant switches to "Closed" | Customers see "Closed now" and cannot add dishes | |
| 65 | Keep the restaurant page open (click it once) and place an order as a customer | A sound and "New order received" within a few seconds | |
| 66 | Open My orders during a delivery | The timeline shows each step reached, with its time | |
| 67 | Open the site on a phone | The menu is at the bottom and nothing scrolls sideways | |
| 78 | Place an order and do not answer it as the restaurant for 5 minutes | It is cancelled, the bell stops, and the customer sees "didn't respond" | |
| 79 | As a delivery partner press "Skip" on an order | It leaves your list; another partner still sees it | |
| 80 | Leave a ready order untaken | The bell stops after about a minute; after 10 minutes the admin sees a warning | |
| 81 | As a delivery partner, edit name, phone and vehicle number in Profile | The new details are saved and shown to customers | |
| 82 | Change the password with a wrong current password, then the right one | Refused, then changed | |
| 83 | As delivery partner, open Earnings and switch between Today, This week, This month, All time | Figures match the delivery history below | |
| 84 | Deliver a cash order, then as admin press "Mark received" under Delivery | The partner's cash to hand over becomes zero | |
| 85 | As admin, change the three amounts under Amounts | New orders use them; old earnings do not change | |
