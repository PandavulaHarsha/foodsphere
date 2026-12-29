import { EmptyState } from '../components/EmptyState'
import { Link } from 'react-router-dom'
import { useCart } from '../cart-context'
import { Bill } from '../components/Bill'
import { CouponBox } from '../components/CouponBox'
import { QuantityButtons } from '../components/QuantityButtons'
import { rupees } from '../types'

export function CartPage() {
  const { cart, busy, setQuantity } = useCart()

  const { error } = useCart()

  if (!cart) return <p>{error || 'Loading...'}</p>
  if (cart.items.length === 0)
    return (
      <EmptyState icon="🛒" title="Your cart is empty" text="Good food is waiting. Add a dish to get started.">
        <Link to="/" className="button">
          Browse restaurants
        </Link>
      </EmptyState>
    )

  return (
    <div className="narrow">
      <h1>Your cart</h1>
      <p className="note">From {cart.restaurant_name}</p>
      <ul className="lines">
        {cart.items.map((line) => (
          <li key={line.menu_item_id}>
            <img src={line.image_url} alt="" />
            <div>
              <strong>{line.name}</strong>
              <span className="note">{rupees(line.price_paise)} each</span>
              <button className="link" disabled={busy} onClick={() => setQuantity(line.menu_item_id, 0)}>
                Remove
              </button>
            </div>
            <QuantityButtons id={line.menu_item_id} name={line.name} quantity={line.quantity} />
            <strong>{rupees(line.line_total_paise)}</strong>
          </li>
        ))}
      </ul>
      <CouponBox />
      <Bill {...cart} />
      <Link to="/checkout" className="button">
        Go to checkout
      </Link>
    </div>
  )
}
