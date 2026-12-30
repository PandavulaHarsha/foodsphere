export type Restaurant = {
  id: number
  name: string
  description: string
  category: string
  starting_price_paise: number
  image_url: string
  rating: number
  delivery_minutes: number
  is_open: boolean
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
  section: string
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
  history: { status: string; at: string }[]
  customer_phone: string
  instructions: string
  prep_minutes: number | null
  driver_stars: number | null
}

export const rupees = (paise: number) =>
  `₹${(paise / 100).toLocaleString('en-IN', { minimumFractionDigits: paise % 100 ? 2 : 0, maximumFractionDigits: 2 })}`

export type OwnerOrder = Order & { customer_name: string }

export type OwnerOrders = Page<OwnerOrder> & {
  restaurant_name: string
  counts: Record<'new' | 'active' | 'past', number>
}

export type OwnerMenu = { restaurant_name: string; items: MenuItem[] }

export type OwnerRestaurant = { name: string; status: string; reject_reason: string; dishes: number; image_url: string; is_open: boolean }

export type AdminSummary = {
  restaurants: Record<'pending' | 'approved' | 'rejected', number>
  customers: number
  drivers: Record<'pending' | 'approved' | 'rejected', number>
  orders: number
  stuck_orders: number[]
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
  once_per_customer: boolean
  expires_on: string | null
  active: boolean
  used: number
  discount_given_paise: number
}

export type DriverOrder = Order & { customer_name: string; restaurant_address: string; restaurant_phone: string }

export type DriverOrders = Page<DriverOrder> & { counts: Record<'available' | 'mine' | 'done', number> }

export type Driver = {
  id: number
  name: string
  email: string
  phone: string
  status: string
  vehicle_number: string
  cash_due_paise: number
}

export type EarningsReport = Page<{
  order_id: number
  delivered_at: string
  restaurant_name: string
  earned_paise: number
  cash_paise: number
  cash_settled: boolean
  stars: number | null
}> & {
  periods: Record<'today' | 'week' | 'month' | 'all', Earnings>
  days: Sales['days']
  cash_due_paise: number
}

export type Amounts = { delivery_fee_paise: number; free_delivery_from_paise: number; driver_pay_paise: number }

export type CartCoupon = {
  code: string
  title: string
  discount_paise: number
  problem: string
  expires_on: string | null
}

export const shortDate = (day: string) =>
  new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })

export const SECTIONS = ['Starters', 'Main course', 'Breads', 'Desserts', 'Drinks']

export type SavedAddress = { id: number; label: string; address: string }

export type Earnings = { deliveries: number; earned_paise: number; cash_paise: number }

export type DriverProfile = {
  name: string
  email: string
  phone: string
  vehicle_number: string
  status: string
  is_online: boolean
  rating: number | null
  today: Earnings
  total: Earnings
  cash_due_paise: number
}

export type Sales = {
  days: { day: string; orders: number; value_paise: number }[]
  top_dishes: { name: string; quantity: number }[]
}

export const PAYMENTS: Record<string, string> = {
  DEMO_UPI: 'UPI',
  DEMO_CARD: 'Card',
  CASH: 'Cash on delivery',
}

export type Review = { author_name: string; stars: number; comment: string }

export type Coupon = { code: string; title: string }

export type Page<T> = { items: T[]; total: number; page: number; pages: number }

export type RestaurantPage = Page<Restaurant> & { categories: string[] }
