import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { useToast } from '../toast-context'
import { rupees, type AdminCoupon } from '../types'
import { useLoad } from '../useLoad'

export function AdminCoupons() {
  const { data, error, refresh } = useLoad<AdminCoupon[]>('/admin/coupons')
  const toast = useToast()
  const [kind, setKind] = useState<'flat' | 'percent'>('flat')
  const [busy, setBusy] = useState(false)

  const add = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const element = event.currentTarget
    const form = new FormData(element)
    const paise = (name: string) => Math.round(Number(form.get(name) ?? 0) * 100)
    setBusy(true)
    try {
      await api('/admin/coupons', {
        code: form.get('code'),
        title: form.get('title'),
        minimum_paise: paise('minimum'),
        flat_paise: kind === 'flat' ? paise('amount') : 0,
        percent: kind === 'percent' ? Number(form.get('percent')) : 0,
        maximum_paise: kind === 'percent' ? paise('maximum') : 0,
        first_order_only: form.has('first'),
      })
      toast('Coupon added')
      element.reset()
      refresh()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  const toggle = async (coupon: AdminCoupon) => {
    try {
      await api(`/admin/coupons/${coupon.code}`, { active: !coupon.active }, 'PUT')
      toast(`${coupon.code} is switched ${coupon.active ? 'off' : 'on'}`)
      refresh()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
  }

  return (
    <div className="narrow">
      <h1>Coupons</h1>
      {error && (
        <p className="down" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <p>Loading...</p>}
      {data?.map((coupon) => (
        <article key={coupon.code} className="order">
          <div className="row">
            <h2>{coupon.code}</h2>
            <span className={coupon.active ? 'ok' : 'down'}>{coupon.active ? 'On' : 'Off'}</span>
          </div>
          <p>{coupon.title}</p>
          <p className="note">
            {coupon.percent
              ? `${coupon.percent}% off, up to ${rupees(coupon.maximum_paise)}`
              : `${rupees(coupon.flat_paise)} off`}{' '}
            · minimum order {rupees(coupon.minimum_paise)}
            {coupon.first_order_only && ' · first order only'}
          </p>
          <button onClick={() => toggle(coupon)}>{coupon.active ? 'Switch off' : 'Switch on'}</button>
        </article>
      ))}
      <form onSubmit={add} className="order">
        <h2>Add a coupon</h2>
        <label>
          Code
          <input name="code" required pattern="[A-Za-z0-9]{3,20}" title="3 to 20 letters or numbers" />
        </label>
        <label>
          Message shown to customers
          <input name="title" required minLength={3} maxLength={120} />
        </label>
        <label>
          Discount type
          <select value={kind} onChange={(event) => setKind(event.target.value as 'flat' | 'percent')}>
            <option value="flat">Amount off</option>
            <option value="percent">Percentage off</option>
          </select>
        </label>
        {kind === 'flat' ? (
          <label>
            Amount off (₹)
            <input name="amount" type="number" required min={1} max={10000} />
          </label>
        ) : (
          <>
            <label>
              Percentage
              <input name="percent" type="number" required min={1} max={90} />
            </label>
            <label>
              Maximum discount (₹)
              <input name="maximum" type="number" required min={1} max={10000} />
            </label>
          </>
        )}
        <label>
          Minimum order (₹)
          <input name="minimum" type="number" required min={1} max={100000} />
        </label>
        <label className="check">
          <input name="first" type="checkbox" />
          First order only
        </label>
        <button disabled={busy}>Add coupon</button>
      </form>
    </div>
  )
}
