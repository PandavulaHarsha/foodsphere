import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useCart } from '../cart-context'
import { rupees, type Order } from '../types'

export function Checkout() {
  const { cart, reload } = useCart()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (!cart) return <p>Loading...</p>
  // While an order is being placed the cart empties; stay here until we move on.
  if (cart.items.length === 0 && !busy) return <Navigate to="/cart" replace />

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const address = new FormData(event.currentTarget).get('address')
    setError('')
    setBusy(true)
    try {
      await api<Order>('/orders', { address })
      navigate('/orders', { state: { placed: true } })
      await reload()
    } catch (problem) {
      setError((problem as ApiError).message)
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
      <p className="row total">
        <span>Total</span>
        <strong>{rupees(cart.total_paise)}</strong>
      </p>
      <form onSubmit={submit}>
        <label>
          Delivery address
          <textarea name="address" rows={3} required minLength={10} maxLength={500} />
        </label>
        <p className="note">This is a demo. No card details are needed and no money is taken.</p>
        {error && (
          <p className="down" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>{busy ? 'Placing order...' : `Demo payment: ${rupees(cart.total_paise)}`}</button>
      </form>
    </div>
  )
}
