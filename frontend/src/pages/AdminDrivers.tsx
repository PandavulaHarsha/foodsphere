import { Loading } from '../components/Loading'
import { useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { EmptyState } from '../components/EmptyState'
import { useToast } from '../toast-context'
import { rupees, type Driver } from '../types'
import { useLoad } from '../useLoad'

const TABS = [
  { id: 'pending', label: 'Waiting' },
  { id: 'approved', label: 'Approved' },
  { id: 'rejected', label: 'Rejected' },
]

export function AdminDrivers() {
  const [params, setParams] = useSearchParams()
  const tab = TABS.find((item) => item.id === params.get('tab')) ?? TABS[0]
  const { data, error, refresh } = useLoad<Driver[]>(`/admin/drivers?status=${tab.id}`, 5000)
  const toast = useToast()

  const decide = async (driver: Driver, action: 'approve' | 'reject') => {
    try {
      await api(`/admin/drivers/${driver.id}/${action}`, {})
      toast(`${driver.name} is ${action === 'approve' ? 'approved' : 'rejected'}`)
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    refresh()
  }

  const receive = async (driver: Driver) => {
    try {
      await api(`/admin/drivers/${driver.id}/cash-received`, { amount_paise: driver.cash_due_paise })
      toast(`${rupees(driver.cash_due_paise)} received from ${driver.name}`)
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    refresh()
  }

  return (
    <div className="narrow">
      <h1>Delivery partners</h1>
      <div className="tools">
        {TABS.map((item) => (
          <button
            key={item.id}
            className="chip"
            aria-pressed={item.id === tab.id}
            onClick={() => setParams({ tab: item.id })}
          >
            {item.label}
          </button>
        ))}
      </div>
      {error && (
        <p className="down" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <Loading />}
      {data?.length === 0 && <EmptyState icon="🛵" title="Nobody here" text="Delivery partner requests appear here." />}
      {data?.map((driver) => (
        <article key={driver.id} className="order">
          <h2>{driver.name}</h2>
          <p className="note">
            {driver.email} · {driver.phone}
            {driver.vehicle_number && ` · ${driver.vehicle_number}`}
          </p>
          {driver.cash_due_paise > 0 && (
            <div className="row notice">
              <span>Cash to collect: {rupees(driver.cash_due_paise)}</span>
              <button onClick={() => receive(driver)}>Mark received</button>
            </div>
          )}
          <div className="row">
            {driver.status !== 'approved' && <button onClick={() => decide(driver, 'approve')}>Approve</button>}
            {driver.status !== 'rejected' && (
              <button className="link" onClick={() => decide(driver, 'reject')}>
                {driver.status === 'pending' ? 'Reject' : 'Remove from deliveries'}
              </button>
            )}
          </div>
        </article>
      ))}
    </div>
  )
}
