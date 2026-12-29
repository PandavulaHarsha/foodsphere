import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api, ApiError, type User } from '../api'
import { useAuth } from '../auth-context'
import { useCart } from '../cart-context'
import { Bill } from '../components/Bill'
import { PAYMENTS, rupees, type Order } from '../types'

export function Checkout() {
  const { cart, reload, applyCoupon } = useCart()
  const { user, updateUser } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (!cart) return <p>Loading...</p>
  // While an order is being placed the cart empties; stay here until we move on.
  if (cart.items.length === 0 && !busy) return <Navigate to="/cart" replace />

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setError('')
    setBusy(true)
    try {
      await api<Order>('/orders', {
        address: form.get('address'),
        payment_method: form.get('payment'),
        save_address: form.get('save') === 'on',
        coupon: cart.coupon_code,
      })
      applyCoupon('')
      api<User>('/auth/me')
        .then(updateUser)
        .catch(() => {})
      toast('Order placed! We are on it.')
      navigate('/orders')
      await reload()
    } catch (problem) {
      setError((problem as ApiError).message)
      toast((problem as ApiError).message, 'error')
      setBusy(false)
      await reload()
    }
  }

  return (
    <div className="narrow">
      <h1>Checkout</h1>
      <ul className="summary">
        {cart.items.map((line) => (
          <li key={line.menu_item_id} className="row">
            <span>
              {line.quantity} × {line.name}
            </span>
            <span>{rupees(line.line_total_paise)}</span>
          </li>
        ))}
      </ul>
      <Bill {...cart} />
      <form onSubmit={submit}>
        <label>
          Delivery address
          <textarea name="address" rows={3} required minLength={10} maxLength={500} defaultValue={user?.address} />
        </label>
        <label className="check">
          <input type="checkbox" name="save" defaultChecked />
          Save this address for next time
        </label>
        <fieldset>
          <legend>Payment method</legend>
          {Object.entries(PAYMENTS).map(([value, label], index) => (
            <label key={value} className="check">
              <input type="radio" name="payment" value={value} defaultChecked={index === 0} />
              {label}
            </label>
          ))}
        </fieldset>
        {error && (
          <p className="down" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>{busy ? 'Placing order...' : `Place order · ${rupees(cart.total_paise)}`}</button>
      </form>
    </div>
  )
}
