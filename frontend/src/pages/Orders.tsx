import { useLocation } from 'react-router-dom'
import { rupees, type Order } from '../types'
import { useLoad } from '../useLoad'

const STEPS = ['Placed', 'Preparing', 'Out for delivery', 'Delivered']

export function Orders() {
  const { data, error } = useLoad<Order[]>('/orders', 10000)
  const justPlaced = useLocation().state?.placed

  return (
    <div className="narrow">
      <h1>My orders</h1>
      {justPlaced && <p className="ok">Order placed. The status below updates on its own.</p>}
      {error && <p className="down">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data?.length === 0 && <p>You have no orders yet.</p>}
      {data?.map((order) => (
        <article key={order.id} className="order">
          <div className="row">
            <h2>{order.restaurant_name}</h2>
            <strong>{rupees(order.total_paise)}</strong>
          </div>
          <p className="note">
            Order {order.id} · {new Date(order.created_at).toLocaleString('en-IN')} · Demo payment
          </p>
          <ol className="steps" aria-label={`Status: ${order.status}`}>
            {STEPS.map((step, index) => (
              <li key={step} className={index <= STEPS.indexOf(order.status) ? 'done' : ''}>
                {step}
              </li>
            ))}
          </ol>
          <ul className="summary">
            {order.items.map((item) => (
              <li key={item.name}>
                {item.quantity} × {item.name}
              </li>
            ))}
          </ul>
          <p className="note">Deliver to: {order.address}</p>
        </article>
      ))}
    </div>
  )
}
