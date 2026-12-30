import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { BarChart } from '../components/BarChart'
import { EmptyState } from '../components/EmptyState'
import { Loading } from '../components/Loading'
import { Pagination } from '../components/Pagination'
import { rupees, type EarningsReport } from '../types'
import { useLoad } from '../useLoad'

const PERIODS = { today: 'Today', week: 'This week', month: 'This month', all: 'All time' } as const

export function DriverEarnings() {
  const [params, setParams] = useSearchParams()
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)
  const [period, setPeriod] = useState<keyof typeof PERIODS>('today')
  const { data, error } = useLoad<EarningsReport>(`/driver/earnings?page=${page}`, 10000)

  if (error) return <p className="down">{error}</p>
  if (!data) return <Loading />

  const chosen = data.periods[period]

  return (
    <div className="narrow">
      <h1>Earnings</h1>
      <div className="tools">
        {Object.entries(PERIODS).map(([key, label]) => (
          <button
            key={key}
            className="chip"
            aria-pressed={key === period}
            onClick={() => setPeriod(key as keyof typeof PERIODS)}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="stats">
        <p>
          <strong>{rupees(chosen.earned_paise)}</strong>Earned
        </p>
        <p>
          <strong>{chosen.deliveries}</strong>Deliveries
        </p>
        <p>
          <strong>{rupees(chosen.cash_paise)}</strong>Cash collected
        </p>
      </div>
      <p className={data.cash_due_paise ? 'notice' : 'note'}>
        {data.cash_due_paise ? (
          <>
            <strong>Cash to hand over: {rupees(data.cash_due_paise)}.</strong> The admin marks it when received.
          </>
        ) : (
          'You have no cash to hand over.'
        )}
      </p>
      <section className="order">
        <h2>Last 7 days</h2>
        <BarChart days={data.days} unit="delivery" />
      </section>
      <h2 className="section-title">Delivery history</h2>
      {data.total === 0 && <EmptyState icon="🛵" title="No deliveries yet" text="Finished deliveries appear here." />}
      {data.items.map((item) => (
        <article key={item.order_id} className="order">
          <div className="row">
            <strong>{item.restaurant_name}</strong>
            <strong className="ok">+{rupees(item.earned_paise)}</strong>
          </div>
          <p className="note">
            Order {item.order_id} · {new Date(item.delivered_at).toLocaleString('en-IN')}
          </p>
          <p className="note">
            {item.cash_paise
              ? `Cash ${rupees(item.cash_paise)} · ${item.cash_settled ? 'handed over' : 'to hand over'}`
              : 'Paid online'}
            {item.stars && ` · rated ★ ${item.stars}`}
          </p>
        </article>
      ))}
      <Pagination page={page} pages={data.pages} onChange={(next) => setParams({ page: String(next) })} />
    </div>
  )
}
