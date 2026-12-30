import { Loading } from '../components/Loading'
import { EmptyState } from '../components/EmptyState'
import { useToast } from '../toast-context'
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useCart } from '../cart-context'
import { Pagination } from '../components/Pagination'
import { RateOrder } from '../components/RateOrder'
import { Timeline } from '../components/Timeline'
import { PAYMENTS, rupees, type Order, type Page } from '../types'
import { useLoad } from '../useLoad'

export function Orders() {
  const [params, setParams] = useSearchParams()
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const { data: result, error, refresh } = useLoad<Page<Order>>(`/orders?page=${page}`, 5000)
  const data = result?.items
  const { cart, reload } = useCart()
  const navigate = useNavigate()
  const toast = useToast()
  // The button that was pressed once and is waiting for a second press.
  const [confirming, setConfirming] = useState('')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  const run = async (action: () => Promise<void>) => {
    setBusy(true)
    setProblem('')
    try {
      await action()
    } catch (failure) {
      setProblem((failure as ApiError).message)
      toast((failure as ApiError).message, 'error')
      refresh()
    }
    setConfirming('')
    setBusy(false)
  }

  const cancel = (id: number) => {
    if (confirming !== `cancel-${id}`) return setConfirming(`cancel-${id}`)
    run(async () => {
      await api(`/orders/${id}/cancel`, {})
      toast('Your order has been cancelled')
      refresh()
    })
  }

  const reorder = (id: number) => {
    // Reordering empties the cart, so ask first if it holds anything.
    if (cart?.items.length && confirming !== `reorder-${id}`) return setConfirming(`reorder-${id}`)
    run(async () => {
      await api(`/orders/${id}/reorder`, {})
      await reload()
      toast('Added your earlier order to the cart')
      navigate('/cart')
    })
  }

  return (
    <div className="narrow">
      <h1>My orders</h1>
      {(problem || error) && (
        <p className="down" role="alert">
          {problem || error}
        </p>
      )}
      {!data && !error && <Loading />}
      {result?.total === 0 && (
        <EmptyState icon="🧾" title="No orders yet" text="Your orders will appear here once you place one.">
          <Link to="/" className="button">
            Order something tasty
          </Link>
        </EmptyState>
      )}
      {!!result?.total && data?.length === 0 && (
        <EmptyState icon="📄" title="Nothing on this page" text="Your orders are on the earlier pages.">
          <button onClick={() => setParams({})}>Go to the first page</button>
        </EmptyState>
      )}
      {data?.map((order) => (
        <article key={order.id} className="order">
          <div className="row">
            <h2>{order.restaurant_name}</h2>
            <strong>{rupees(order.total_paise)}</strong>
          </div>
          <p className="note">
            Order {order.id} · {new Date(order.created_at).toLocaleString('en-IN')} ·{' '}
            {PAYMENTS[order.payment_method] ?? 'Paid online'}
          </p>
          {order.status === 'Preparing' && order.prep_minutes && (
            <p className="ok">The restaurant expects your food to be ready in about {order.prep_minutes} minutes.</p>
          )}
          <Timeline order={order} />
          {order.driver_name && order.status !== 'Delivered' && (
            <p>
              <strong>{order.driver_name}</strong> is your delivery partner ·{' '}
              {order.driver_phone}
            </p>
          )}
          {order.delivery_code && order.status !== 'Placed' && (
            <p className="code">
              Delivery code <strong>{order.delivery_code}</strong>
              <span className="note">Tell it to the delivery partner only when you get your food.</span>
            </p>
          )}
          <ul className="summary">
            {order.items.map((item) => (
              <li key={item.name}>
                {item.quantity} × {item.name}
              </li>
            ))}
          </ul>
          {order.discount_paise > 0 && (
            <p className="ok">
              You saved {rupees(order.discount_paise)} with {order.coupon_code}
            </p>
          )}
          <p className="note">Deliver to: {order.address}</p>
          {order.instructions && <p className="note">Instructions: {order.instructions}</p>}
          <p>
            <Link to={`/orders/${order.id}/bill`}>View bill</Link>
          </p>
          {order.review_stars !== null && <p className="rating">You rated this ★ {order.review_stars}</p>}
          {order.status === 'Delivered' && order.review_stars === null && <RateOrder id={order.id} driver={order.driver_name} onDone={refresh} />}
          <div className="row">
            <button disabled={busy} onClick={() => reorder(order.id)}>
              {confirming === `reorder-${order.id}` ? 'Replace my cart?' : 'Reorder'}
            </button>
            {order.status === 'Placed' && (
              <button className="link" disabled={busy} onClick={() => cancel(order.id)}>
                {confirming === `cancel-${order.id}` ? 'Yes, cancel this order' : 'Cancel order'}
              </button>
            )}
          </div>
        </article>
      ))}
      {result && <Pagination page={page} pages={result.pages} onChange={(next) => setParams({ page: String(next) })} />}
    </div>
  )
}
