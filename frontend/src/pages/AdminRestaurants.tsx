import { Loading } from '../components/Loading'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { EmptyState } from '../components/EmptyState'
import { Pagination } from '../components/Pagination'
import { SalesChart } from '../components/SalesChart'
import { useToast } from '../toast-context'
import { rupees, type AdminRestaurant, type AdminSummary, type Page } from '../types'
import { useLoad } from '../useLoad'

const TABS = [
  { id: 'pending', label: 'Waiting', empty: 'New restaurant requests appear here by themselves.' },
  { id: 'approved', label: 'Approved', empty: 'No approved restaurant matches.' },
  { id: 'rejected', label: 'Rejected', empty: 'No restaurant has been rejected.' },
] as const

function Card({ restaurant, onChange }: { restaurant: AdminRestaurant; onChange: () => void }) {
  const toast = useToast()
  const [form, setForm] = useState<'reject' | 'owner' | null>(null)
  const [busy, setBusy] = useState(false)

  const send = async (path: string, body: unknown, message: string) => {
    setBusy(true)
    try {
      await api(`/admin/restaurants/${restaurant.id}/${path}`, body)
      toast(message)
      setForm(null)
      onChange()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  const fields = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    return Object.fromEntries(new FormData(event.currentTarget))
  }

  return (
    <article className="order">
      <div className="row">
        <h2>{restaurant.name}</h2>
        <span className="note">
          {restaurant.category} · {restaurant.dishes} {restaurant.dishes === 1 ? 'dish' : 'dishes'}
        </span>
      </div>
      <p>{restaurant.description}</p>
      {restaurant.address && (
        <p className="note">
          {restaurant.address} · {restaurant.phone}
        </p>
      )}
      <p className="note">
        {restaurant.owner_email ? `Owner: ${restaurant.owner_name} (${restaurant.owner_email})` : 'No owner login yet'}
      </p>
      {restaurant.status === 'rejected' && <p className="down">Reason: {restaurant.reject_reason}</p>}
      <div className="row">
        {restaurant.status !== 'approved' && (
          <button disabled={busy} onClick={() => send('approve', {}, `${restaurant.name} is approved`)}>
            Approve
          </button>
        )}
        {!restaurant.owner_email && (
          <button className="link" onClick={() => setForm(form === 'owner' ? null : 'owner')}>
            Create owner login
          </button>
        )}
        {restaurant.status !== 'rejected' && (
          <button className="link" onClick={() => setForm(form === 'reject' ? null : 'reject')}>
            {restaurant.status === 'pending' ? 'Reject' : 'Take off the site'}
          </button>
        )}
      </div>
      {form === 'reject' && (
        <form onSubmit={(event) => send('reject', fields(event), `${restaurant.name} is rejected`)}>
          <label>
            Reason (the owner will see it)
            <input name="reason" required minLength={3} maxLength={300} />
          </label>
          <button disabled={busy}>Confirm</button>
        </form>
      )}
      {form === 'owner' && (
        <form onSubmit={(event) => send('owner', fields(event), 'Owner login created')}>
          <label>
            Owner name
            <input name="name" required maxLength={100} />
          </label>
          <label>
            Owner email
            <input name="email" type="email" required autoComplete="off" />
          </label>
          <label>
            Password
            <input name="password" type="password" required minLength={8} maxLength={128} autoComplete="new-password" />
          </label>
          <button disabled={busy}>Create login</button>
        </form>
      )}
    </article>
  )
}

export function AdminRestaurants() {
  const [params, setParams] = useSearchParams()
  const tab = TABS.find((item) => item.id === params.get('tab')) ?? TABS[0]
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const search = params.get('q') ?? ''
  const query = new URLSearchParams({ status: tab.id, q: search, page: String(page) })
  const list = useLoad<Page<AdminRestaurant>>(`/admin/restaurants?${query}`, 5000)
  const totals = useLoad<AdminSummary>('/admin/summary', 5000)

  const changed = () => {
    list.refresh()
    totals.refresh()
  }

  return (
    <div className="narrow">
      <h1>Dashboard</h1>
      {!!totals.data?.drivers.pending && (
        <p className="notice">
          <Link to="/admin/drivers">Delivery partners waiting for approval: {totals.data.drivers.pending}</Link>
        </p>
      )}
      {!!totals.data?.stuck_orders.length && (
        <p className="notice rejected" role="alert">
          No delivery partner has taken order {totals.data.stuck_orders.join(', ')} for over 10 minutes.
        </p>
      )}
      {totals.data && (
        <div className="stats">
          <p>
            <strong>{totals.data.orders}</strong>Orders
          </p>
          <p>
            <strong>{rupees(totals.data.order_value_paise)}</strong>Order value
          </p>
          <p>
            <strong>{totals.data.customers}</strong>Customers
          </p>
          <p>
            <strong>{totals.data.restaurants.approved}</strong>Restaurants
          </p>
        </div>
      )}
      <details className="sales">
        <summary>Sales chart and best selling dishes</summary>
        <SalesChart path="/admin/sales" />
      </details>
      <div className="tools">
        {TABS.map((item) => (
          <button
            key={item.id}
            className="chip"
            aria-pressed={item.id === tab.id}
            onClick={() => setParams({ tab: item.id })}
          >
            {item.label} {totals.data && `(${totals.data.restaurants[item.id]})`}
          </button>
        ))}
        <input
          type="search"
          aria-label="Search by restaurant name"
          placeholder="Search by name"
          value={search}
          maxLength={50}
          onChange={(event) => setParams({ tab: tab.id, q: event.target.value }, { replace: true })}
        />
      </div>
      {list.error && (
        <p className="down" role="alert">
          {list.error}
        </p>
      )}
      {!list.data && !list.error && <Loading />}
      {list.data?.items.length === 0 && <EmptyState icon="🏪" title="Nothing here" text={tab.empty} />}
      {list.data?.items.map((restaurant) => (
        <Card key={restaurant.id} restaurant={restaurant} onChange={changed} />
      ))}
      {list.data && (
        <Pagination
          page={page}
          pages={list.data.pages}
          onChange={(next) => setParams({ tab: tab.id, q: search, page: String(next) })}
        />
      )}
    </div>
  )
}
