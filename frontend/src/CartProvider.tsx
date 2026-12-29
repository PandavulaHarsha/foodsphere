import { useToast } from './toast-context'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { api, ApiError } from './api'
import { CartContext } from './cart-context'
import type { Cart } from './types'

export function CartProvider({ children }: { children: ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(null)
  const [error, setError] = useState('')
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  const [coupon, setCoupon] = useState('')
  // A dish waiting for the user to agree to empty a cart from another restaurant.
  const [pending, setPending] = useState<{ menuItemId: number; quantity: number } | null>(null)

  const reload = useCallback(
    () =>
      api<Cart>(`/cart?coupon=${encodeURIComponent(coupon)}`)
        .then(setCart)
        .catch((problem: ApiError) => {
          setError(problem.message)
          toast(problem.message, 'error')
        }),
    [coupon, toast],
  )

  useEffect(() => {
    reload()
  }, [reload])

  const change = async (menuItemId: number, quantity: number, replace = false) => {
    const path = `/cart/items/${menuItemId}`
    setError('')
    setBusy(true)
    try {
      const changed =
        quantity === 0
          ? await api<Cart>(path, undefined, 'DELETE')
          : await api<Cart>(`${path}${replace ? '?replace=true' : ''}`, { quantity }, 'PUT')
      // Ask again so the discount matches the new total.
      setCart(coupon ? await api<Cart>(`/cart?coupon=${encodeURIComponent(coupon)}`) : changed)
      setPending(null)
      const added = changed.items.find((line) => line.menu_item_id === menuItemId)
      if (quantity === 0) toast('Removed from your cart')
      else if (replace) toast(`Started a new cart with ${added?.name ?? 'your dish'}`)
      else if (quantity === 1) toast(`${added?.name ?? 'Dish'} is in your cart`)
      else toast(`${added?.name ?? 'Dish'}: quantity ${quantity}`)
    } catch (problem) {
      const { message } = problem as ApiError
      if (message.includes('another restaurant')) setPending({ menuItemId, quantity })
      else toast(message, 'error')
    } finally {
      setBusy(false)
    }
  }

  const setQuantity = (menuItemId: number, quantity: number) => change(menuItemId, quantity)

  return (
    <CartContext.Provider value={{ cart, error, busy, setQuantity, reload, coupon, applyCoupon: setCoupon }}>
      {children}
      {pending && (
        <div className="overlay">
          <div className="dialog" role="alertdialog" aria-label="Start a new cart?">
            <h2>Start a new cart?</h2>
            <p>Your cart has food from {cart?.restaurant_name ?? 'another restaurant'}. Empty it and add this dish?</p>
            <div className="row">
              <button className="link" onClick={() => setPending(null)}>
                Keep my cart
              </button>
              <button disabled={busy} onClick={() => change(pending.menuItemId, pending.quantity, true)}>
                Empty and add
              </button>
            </div>
          </div>
        </div>
      )}
    </CartContext.Provider>
  )
}
