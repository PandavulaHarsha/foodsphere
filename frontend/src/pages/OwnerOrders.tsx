import { Loading } from '../components/Loading'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { Countdown } from '../components/Countdown'
import { EmptyState } from '../components/EmptyState'
import { OpenSwitch } from '../components/OpenSwitch'
import { Pagination } from '../components/Pagination'
import { useToast } from '../toast-context'
import { PAYMENTS, rupees, type OwnerOrder, type OwnerOrders as Orders } from '../types'
import { useLoad } from '../useLoad'

const TABS = [
  { id: 'new', label: 'New', empty: 'New orders appear here by themselves.' },
  { id: 'active', label: 'In progress', empty: 'Orders you accept appear here.' },
  { id: 'past', label: 'Past', empty: 'Delivered, cancelled and rejected orders appear here.' },
] as const

// The next step for an order, by the status it has now.
const NEXT: Record<string, { action: string; label: string }> = {
  Placed: { action: 'accept', label: 'Accept order' },
  Preparing: { action: 'ready', label: 'Food is ready' },
}

export function OwnerOrders() {
  const [params, setParams] = useSearchParams()
  const tab = TABS.find((item) => item.id === params.get('tab')) ?? TABS[0]
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const { data, error, refresh } = useLoad<Orders>(`/owner/orders?tab=${tab.id}&page=${page}`, 5000)
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  // Rejecting cannot be undone, so it takes a second press.
  const [rejecting, setRejecting] = useState(0)

  const [minutes, setMinutes] = useState(20)

  const act = async (order: OwnerOrder, action: string) => {
    setBusy(true)
    try {
      const body = action === 'accept' ? { prep_minutes: minutes } : {}
      const changed = await api<OwnerOrder>(`/owner/orders/${order.id}/${action}`, body)
      toast(`Order ${order.id} is now: ${changed.status}`)
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    refresh()
    setRejecting(0)
    setBusy(false)
  }

  return (
    <div className="narrow">
      <div className="row">
        <h1>{data?.restaurant_name ?? 'Orders'}</h1>
        <OpenSwitch />
      </div>
      <div className="tools">
        {TABS.map((item) => (
          <button
            key={item.id}
            className="chip"
            aria-pressed={item.id === tab.id}
            onClick={() => setParams({ tab: item.id })}
          >
            {item.label} {data && `(${data.counts[item.id]})`}
          </button>
        ))}
      </div>
      {error && (
        <p className="down" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <Loading />}
      {data?.items.length === 0 && <EmptyState icon="🧾" title="No orders here" text={tab.empty} />}
      {data?.items.map((order) => (
        <article key={order.id} className="order">
          <div className="row">
            <h2>
              Order {order.id} · {order.customer_name}
            </h2>
            <strong>{rupees(order.total_paise)}</strong>
          </div>
          <p className="note">
            {new Date(order.created_at).toLocaleString('en-IN')} · {PAYMENTS[order.payment_method] ?? 'Paid online'} ·{' '}
            {order.status}
          </p>
          <ul className="summary">
            {order.items.map((item) => (
              <li key={item.name}>
                {item.quantity} × {item.name}
              </li>
            ))}
          </ul>
          <p className="note">
            Deliver to: {order.address} · Phone: {order.customer_phone || 'not given'}
          </p>
          {order.instructions && <p className="instructions">📝 {order.instructions}</p>}
          {order.status === 'Preparing' && order.prep_minutes && <p className="note">Promised in {order.prep_minutes} minutes</p>}
          {order.status === 'Placed' && (
            <label className="sort">
              Ready in
              <select value={minutes} onChange={(event) => setMinutes(Number(event.target.value))}>
                {[10, 15, 20, 30, 45, 60].map((value) => (
                  <option key={value} value={value}>
                    {value} minutes
                  </option>
                ))}
              </select>
            </label>
          )}
          {(order.status === 'Ready for pickup' || order.status === 'Out for delivery') && (
            <p>
              {order.driver_name
                ? `Delivery partner: ${order.driver_name} (${order.driver_phone})`
                : 'Waiting for a delivery partner to take it'}
            </p>
          )}
          {order.status === 'Placed' && <Countdown since={order.created_at} />}
          {NEXT[order.status] && (
            <div className="row">
              <button disabled={busy} onClick={() => act(order, NEXT[order.status].action)}>
                {NEXT[order.status].label}
              </button>
              {order.status === 'Placed' && (
                <button
                  className="link"
                  disabled={busy}
                  onClick={() => (rejecting === order.id ? act(order, 'reject') : setRejecting(order.id))}
                >
                  {rejecting === order.id ? 'Yes, reject this order' : 'Reject'}
                </button>
              )}
            </div>
          )}
        </article>
      ))}
      {data && <Pagination page={page} pages={data.pages} onChange={(next) => setParams({ tab: tab.id, page: String(next) })} />}
    </div>
  )
}
