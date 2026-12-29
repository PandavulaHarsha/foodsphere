import { createContext, useContext } from 'react'
import type { Cart } from './types'

type CartState = {
  cart: Cart | null
  error: string
  busy: boolean
  // Sets how many of a dish are in the cart. Zero removes it.
  setQuantity: (menuItemId: number, quantity: number) => Promise<void>
  reload: () => Promise<void>
}

export const CartContext = createContext<CartState | null>(null)

export function useCart(): CartState {
  const cart = useContext(CartContext)
  if (!cart) throw new Error('useCart must be used inside CartProvider')
  return cart
}
