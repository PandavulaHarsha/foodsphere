export type Restaurant = {
  id: number
  name: string
  description: string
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
  total_paise: number
}

export type Order = {
  id: number
  restaurant_name: string
  status: string
  total_paise: number
  address: string
  payment_method: string
  created_at: string
  items: { name: string; price_paise: number; quantity: number }[]
}

export const rupees = (paise: number) =>
  `₹${(paise / 100).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
