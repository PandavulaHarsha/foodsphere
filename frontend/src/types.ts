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
  driver_name: string
  driver_phone: string
  delivery_code: string
}

export const rupees = (paise: number) =>
  `₹${(paise / 100).toLocaleString('en-IN', { minimumFractionDigits: paise % 100 ? 2 : 0, maximumFractionDigits: 2 })}`

export type OwnerOrder = Order & { customer_name: string }

export type OwnerOrders = Page<OwnerOrder> & {
  restaurant_name: string
  counts: Record<'new' | 'active' | 'past', number>
}

export type OwnerMenu = { restaurant_name: string; items: MenuItem[] }

export type OwnerRestaurant = { name: string; status: string; reject_reason: string; dishes: number; image_url: string }

export type AdminSummary = {
  restaurants: Record<'pending' | 'approved' | 'rejected', number>
  customers: number
  drivers: Record<'pending' | 'approved' | 'rejected', number>
  orders: number
  order_value_paise: number
}

export type AdminRestaurant = {
  id: number
  name: string
  category: string
  description: string
  address: string
  phone: string
  status: string
  reject_reason: string
  dishes: number
  owner_name: string | null
  owner_email: string | null
}

export type AdminCoupon = {
  code: string
  title: string
  minimum_paise: number
  flat_paise: number
  percent: number
  maximum_paise: number
  first_order_only: boolean
  active: boolean
}

export type DriverOrder = Order & { customer_name: string; restaurant_address: string; restaurant_phone: string }

export type DriverOrders = Page<DriverOrder> & { counts: Record<'available' | 'mine' | 'done', number> }

export type Driver = { id: number; name: string; email: string; phone: string; status: string }

export const PAYMENTS: Record<string, string> = {
  DEMO_UPI: 'UPI',
  DEMO_CARD: 'Card',
  CASH: 'Cash on delivery',
}

export type Review = { author_name: string; stars: number; comment: string }

export type Coupon = { code: string; title: string }

export type Page<T> = { items: T[]; total: number; page: number; pages: number }

export type RestaurantPage = Page<Restaurant> & { categories: string[] }
