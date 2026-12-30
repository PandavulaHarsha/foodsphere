import { Loading } from '../components/Loading'
import { useSearchParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { Pagination } from '../components/Pagination'
import { rupees, type OwnerOrder, type Page } from '../types'
import { useLoad } from '../useLoad'

export function AdminOrders() {
  const [params, setParams] = useSearchParams()
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const { data, error } = useLoad<Page<OwnerOrder>>(`/admin/orders?page=${page}`, 10000)

  return (
    <div className="narrow">
      <h1>All orders</h1>
      {error && (
        <p className="down" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <Loading />}
      {data?.total === 0 && <EmptyState icon="🧾" title="No orders yet" text="Customer orders appear here." />}
      {data?.items.map((order) => (
        <article key={order.id} className="order">
          <div className="row">
            <h2>{order.restaurant_name}</h2>
            <strong>{rupees(order.total_paise)}</strong>
          </div>
          <p className="note">
            Order {order.id} · {order.customer_name} · {new Date(order.created_at).toLocaleString('en-IN')}
          </p>
          <p>{order.status}</p>
        </article>
      ))}
      {data && <Pagination page={page} pages={data.pages} onChange={(next) => setParams({ page: String(next) })} />}
    </div>
  )
}
