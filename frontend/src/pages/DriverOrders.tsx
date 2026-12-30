import { Loading } from '../components/Loading'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { EmptyState } from '../components/EmptyState'
import { Pagination } from '../components/Pagination'
import { SoundButton } from '../components/SoundButton'
import { useToast } from '../toast-context'
import { rupees, type DriverOrder, type DriverOrders as Orders, type DriverProfile } from '../types'
import { useBell } from '../useBell'
import { useLoad } from '../useLoad'

const TABS = [
  { id: 'available', label: 'Available', empty: 'Orders appear here when a restaurant says the food is ready.' },
  { id: 'mine', label: 'My deliveries', empty: 'Orders you take appear here.' },
  { id: 'done', label: 'Delivered', empty: 'Your finished deliveries appear here.' },
] as const

function Job({ order, onChange }: { order: DriverOrder; onChange: () => void }) {
  const toast = useToast()
  const [busy, setBusy] = useState(false)

  const act = async (action: string, body: unknown, message: string) => {
    setBusy(true)
    try {
      await api(`/driver/orders/${order.id}/${action}`, body)
      toast(message)
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    onChange()
    setBusy(false)
  }

  const deliver = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    act('deliver', Object.fromEntries(new FormData(event.currentTarget)), 'Delivered. Well done!')
  }

  return (
    <article className="order">
      <div className="row">
        <h2>
          Order {order.id} · {order.restaurant_name}
        </h2>
        <strong>{rupees(order.total_paise)}</strong>
      </div>
      <p>
        <strong>Collect from:</strong> {order.restaurant_address || order.restaurant_name} {order.restaurant_phone}
      </p>
      <p>
        <strong>Deliver to:</strong> {order.customer_name}, {order.address}
      </p>
      {order.customer_phone && (
        <p>
          <strong>Customer phone:</strong> {order.customer_phone}
        </p>
      )}
      {order.instructions && <p className="instructions">📝 {order.instructions}</p>}
      {order.payment_method === 'CASH' && <p className="down">Collect {rupees(order.total_paise)} in cash</p>}
      <ul className="summary">
        {order.items.map((item) => (
          <li key={item.name}>
            {item.quantity} × {item.name}
          </li>
        ))}
      </ul>
      {!order.driver_name && order.status === 'Ready for pickup' && (
        <button disabled={busy} onClick={() => act('claim', {}, 'This delivery is yours')}>
          Take this order
        </button>
      )}
      {!order.driver_name && order.status === 'Ready for pickup' && (
        <button className="link skip" disabled={busy} onClick={() => act('skip', {}, 'Skipped. Others can still take it.')}>
          Skip
        </button>
      )}
      {order.driver_name && order.status === 'Ready for pickup' && (
        <button disabled={busy} onClick={() => act('pickup', {}, 'On the way to the customer')}>
          I have picked up the food
        </button>
      )}
      {order.status === 'Out for delivery' && (
        <form onSubmit={deliver}>
          <label>
            4-digit code from the customer
            <input name="code" required inputMode="numeric" pattern="[0-9]{4}" maxLength={4} autoComplete="off" />
          </label>
          <button disabled={busy}>Mark delivered</button>
        </form>
      )}
    </article>
  )
}

function Jobs() {
  const [params, setParams] = useSearchParams()
  const tab = TABS.find((item) => item.id === params.get('tab')) ?? TABS[0]
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const { data, error, refresh } = useLoad<Orders>(`/driver/orders?tab=${tab.id}&page=${page}`, 5000)

  return (
    <>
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
      {data?.items.length === 0 && <EmptyState icon="🛵" title="Nothing here yet" text={tab.empty} />}
      {data?.items.map((order) => (
        <Job key={order.id} order={order} onChange={refresh} />
      ))}
      {data && (
        <Pagination page={page} pages={data.pages} onChange={(next) => setParams({ tab: tab.id, page: String(next) })} />
      )}
    </>
  )
}

const RING_FOR_MS = 60_000

// How many of these orders appeared within the last minute. Older ones no longer ring.
function useFreshCount(orders: DriverOrder[]) {
  const seen = useRef(new Map<number, number>())
  const [fresh, setFresh] = useState(0)
  const ids = orders.map((order) => order.id).join(',')

  useEffect(() => {
    const update = () => {
      const now = Date.now()
      const listed = ids ? ids.split(',').map(Number) : []
      for (const id of listed) if (!seen.current.has(id)) seen.current.set(id, now)
      setFresh(listed.filter((id) => now - seen.current.get(id)! < RING_FOR_MS).length)
    }
    update()
    const timer = setInterval(update, 2000)
    return () => clearInterval(timer)
  }, [ids])

  return fresh
}

function Dashboard({ profile, refresh }: { profile: DriverProfile; refresh: () => void }) {
  const toast = useToast()
  const available = useLoad<Orders>('/driver/orders?tab=available&page_size=10', 5000)
  const fresh = useFreshCount(profile.is_online ? (available.data?.items ?? []) : [])
  const bell = useBell(available.data && fresh, 'Food is ready for pickup')
  const [busy, setBusy] = useState(false)

  const flip = async () => {
    setBusy(true)
    try {
      await api('/driver/online', { is_online: !profile.is_online }, 'PUT')
      toast(profile.is_online ? 'You are offline' : 'You are online')
      refresh()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  return (
    <>
      <div className="row tools">
        <button
          className={profile.is_online ? 'switch on' : 'switch'}
          role="switch"
          aria-checked={profile.is_online}
          disabled={busy}
          onClick={flip}
        >
          <span aria-hidden="true" />
          {profile.is_online ? 'Online' : 'Offline'}
        </button>
        <SoundButton {...bell} />
      </div>
      <div className="stats">
        <p>
          <strong>{rupees(profile.today.earned_paise)}</strong>Earned today ({profile.today.deliveries})
        </p>
        <p>
          <strong>{rupees(profile.total.earned_paise)}</strong>Earned in total ({profile.total.deliveries})
        </p>
        <p>
          <strong>{rupees(profile.today.cash_paise)}</strong>Cash to hand over today
        </p>
        <p>
          <strong>{profile.rating ? `★ ${profile.rating.toFixed(1)}` : 'New'}</strong>Your rating
        </p>
      </div>
      {!profile.is_online && <p className="notice">You are offline. Go online to see new orders.</p>}
      <Jobs />
    </>
  )
}

export function DriverOrders() {
  const { data, refresh } = useLoad<DriverProfile>('/driver/me', 5000)

  return (
    <div className="narrow">
      <h1>Deliveries</h1>
      {!data && <Loading />}
      {data?.status === 'pending' && (
        <p className="notice" role="status">
          <strong>Waiting for approval.</strong> Orders will appear here once you are approved.
        </p>
      )}
      {data?.status === 'rejected' && (
        <p className="notice rejected" role="status">
          <strong>Your account is not approved for deliveries.</strong>
        </p>
      )}
      {data?.status === 'approved' && <Dashboard profile={data} refresh={refresh} />}
    </div>
  )
}
