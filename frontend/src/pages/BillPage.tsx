import { Link, useParams } from 'react-router-dom'
import { Bill } from '../components/Bill'
import { Loading } from '../components/Loading'
import { PAYMENTS, rupees, type Order } from '../types'
import { useLoad } from '../useLoad'

export function BillPage() {
  const { id } = useParams()
  const { data: order, error } = useLoad<Order>(`/orders/${encodeURIComponent(id ?? '')}`)

  if (error) return <p className="down">{error}</p>
  if (!order) return <Loading cards={1} />

  return (
    <div className="narrow">
      <article className="order printable">
        <h1>FoodSphere</h1>
        <p className="note">
          Bill for order {order.id} · {new Date(order.created_at).toLocaleString('en-IN')}
        </p>
        <h2>{order.restaurant_name}</h2>
        <p className="note">Delivered to: {order.address}</p>
        <ul className="summary">
          {order.items.map((item) => (
            <li key={item.name} className="row">
              <span>
                {item.quantity} × {item.name}
              </span>
              <span>{rupees(item.price_paise * item.quantity)}</span>
            </li>
          ))}
        </ul>
        <Bill {...order} />
        <p className="note">
          Payment method: {PAYMENTS[order.payment_method] ?? order.payment_method} · Status: {order.status}
        </p>
      </article>
      <div className="row no-print">
        <button onClick={() => window.print()}>Download or print</button>
        <Link to="/orders">Back to my orders</Link>
      </div>
    </div>
  )
}
