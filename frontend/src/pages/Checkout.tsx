import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api, ApiError, type User } from '../api'
import { useAuth } from '../auth-context'
import { useCart } from '../cart-context'
import { Bill } from '../components/Bill'
import { PAYMENTS, rupees, type Order, type SavedAddress } from '../types'
import { useLoad } from '../useLoad'

export function Checkout() {
  const { cart, reload, applyCoupon } = useCart()
  const { user, updateUser } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { data: saved } = useLoad<SavedAddress[]>('/addresses')
  // What was chosen or typed. Until then the last used address is shown.
  const [address, setAddress] = useState<string | null>(null)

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
        address_label: form.get('label'),
        phone: form.get('phone'),
        instructions: form.get('instructions'),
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
        {!!saved?.length && (
          <div className="tools" role="group" aria-label="Saved addresses">
            {saved.map((entry) => (
              <button
                type="button"
                key={entry.id}
                className="chip"
                aria-pressed={(address ?? user?.address) === entry.address}
                onClick={() => setAddress(entry.address)}
              >
                {entry.label}
              </button>
            ))}
          </div>
        )}
        <label>
          Delivery address
          <textarea
            name="address"
            rows={3}
            required
            minLength={10}
            maxLength={500}
            value={address ?? user?.address ?? ''}
            onChange={(event) => setAddress(event.target.value)}
          />
        </label>
        <label className="check">
          <input type="checkbox" name="save" defaultChecked />
          Save this address as
          <select name="label" aria-label="Save address as">
            <option>Home</option>
            <option>Office</option>
            <option>Other</option>
          </select>
        </label>
        <label>
          Phone number
          <input
            name="phone"
            type="tel"
            required
            inputMode="numeric"
            pattern="[0-9]{10}"
            title="10 digits"
            defaultValue={user?.phone}
            onInput={(event) => (event.currentTarget.value = event.currentTarget.value.replace(/\D/g, '').slice(0, 10))}
          />
        </label>
        <label>
          Delivery instructions (optional)
          <input name="instructions" maxLength={200} placeholder="For example: ring the bell" />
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
