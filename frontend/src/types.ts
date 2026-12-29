export type Restaurant = {
  id: number
  name: string
  description: string
  category: string
  starting_price_paise: number
  image_url: string
  rating: number
  delivery_minutes: number
  matching_dishes: string[]
}

export type MenuItem = {
  id: number
  name: string
  price_paise: number
  image_url: string
  is_veg: boolean
  is_available: boolean
  description: string
  is_bestseller: boolean
}

export type Menu = { restaurant: Restaurant; items: MenuItem[] }

export type CartLine = {
  menu_item_id: number
  name: string
  price_paise: number
  image_url: string
  quantity: number
  line_total_paise: number
}

export type Cart = {
  restaurant_id: number | null
  restaurant_name: string | null
  items: CartLine[]
  item_total_paise: number
  delivery_fee_paise: number
  tax_paise: number
  total_paise: number
  coupon_code: string
  discount_paise: number
  coupon_error: string
}

export type Order = {
  id: number
  restaurant_name: string
  status: string
  coupon_code: string
  discount_paise: number
  review_stars: number | null
  item_total_paise: number
  delivery_fee_paise: number
  tax_paise: number
  total_paise: number
  address: string
  payment_method: string
  created_at: string
  items: { name: string; price_paise: number; quantity: number }[]
}

export const rupees = (paise: number) =>
  `₹${(paise / 100).toLocaleString('en-IN', { minimumFractionDigits: paise % 100 ? 2 : 0, maximumFractionDigits: 2 })}`

export const PAYMENTS: Record<string, string> = {
  DEMO_UPI: 'Demo UPI',
  DEMO_CARD: 'Demo card',
  CASH: 'Cash on delivery',
}

export type Review = { author_name: string; stars: number; comment: string }

export type Coupon = { code: string; title: string }

export type Page<T> = { items: T[]; total: number; page: number; pages: number }

export type RestaurantPage = Page<Restaurant> & { categories: string[] }
