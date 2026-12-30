import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { Loading } from '../components/Loading'
import { useToast } from '../toast-context'
import { rupees, shortDate, type AdminCoupon } from '../types'
import { useLoad } from '../useLoad'

// Adds a new coupon, or changes the one given.
function CouponForm({ coupon, onDone, onCancel }: { coupon?: AdminCoupon; onDone: () => void; onCancel?: () => void }) {
  const toast = useToast()
  const [kind, setKind] = useState<'flat' | 'percent'>(coupon?.percent ? 'percent' : 'flat')
  const [busy, setBusy] = useState(false)
  const inRupees = (paise?: number) => (paise ? paise / 100 : undefined)

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const element = event.currentTarget
    const form = new FormData(element)
    const paise = (name: string) => Math.round(Number(form.get(name) ?? 0) * 100)
    const details = {
      title: form.get('title'),
      minimum_paise: paise('minimum'),
      flat_paise: kind === 'flat' ? paise('amount') : 0,
      percent: kind === 'percent' ? Number(form.get('percent')) : 0,
      maximum_paise: kind === 'percent' ? paise('maximum') : 0,
      first_order_only: form.has('first'),
      once_per_customer: form.has('once'),
      expires_on: form.get('expires') || null,
    }
    setBusy(true)
    try {
      if (coupon) await api(`/admin/coupons/${coupon.code}/details`, details, 'PUT')
      else await api('/admin/coupons', { ...details, code: form.get('code') })
      toast(coupon ? 'Coupon saved' : 'Coupon added')
      element.reset()
      onDone()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  return (
    <form onSubmit={save} className="order">
      <h2>{coupon ? `Edit ${coupon.code}` : 'Add a coupon'}</h2>
      {!coupon && (
        <label>
          Code
          <input name="code" required pattern="[A-Za-z0-9]{3,20}" title="3 to 20 letters or numbers" />
        </label>
      )}
      <label>
        Message shown to customers
        <input name="title" required minLength={3} maxLength={120} defaultValue={coupon?.title} />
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
          <input name="amount" type="number" required min={1} max={10000} defaultValue={inRupees(coupon?.flat_paise)} />
        </label>
      ) : (
        <>
          <label>
            Percentage
            <input name="percent" type="number" required min={1} max={90} defaultValue={coupon?.percent || undefined} />
          </label>
          <label>
            Maximum discount (₹)
            <input
              name="maximum"
              type="number"
              required
              min={1}
              max={10000}
              defaultValue={inRupees(coupon?.maximum_paise)}
            />
          </label>
        </>
      )}
      <label>
        Minimum order (₹)
        <input
          name="minimum"
          type="number"
          required
          min={1}
          max={100000}
          defaultValue={inRupees(coupon?.minimum_paise)}
        />
      </label>
      <label>
        Last valid day (leave empty for no expiry)
        <input name="expires" type="date" defaultValue={coupon?.expires_on ?? ''} />
      </label>
      <label className="check">
        <input name="once" type="checkbox" defaultChecked={coupon?.once_per_customer} />
        Each customer can use it once
      </label>
      <label className="check">
        <input name="first" type="checkbox" defaultChecked={coupon?.first_order_only} />
        First order only
      </label>
      <div className="row">
        <button disabled={busy}>{coupon ? 'Save changes' : 'Add coupon'}</button>
        {onCancel && (
          <button type="button" className="link" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export function AdminCoupons() {
  const { data, error, refresh } = useLoad<AdminCoupon[]>('/admin/coupons')
  const toast = useToast()
  const [editing, setEditing] = useState('')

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
      {!data && !error && <Loading />}
      {data?.map((coupon) =>
        editing === coupon.code ? (
          <CouponForm
            key={coupon.code}
            coupon={coupon}
            onCancel={() => setEditing('')}
            onDone={() => {
              setEditing('')
              refresh()
            }}
          />
        ) : (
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
              {coupon.once_per_customer && ' · once per customer'}
              {coupon.expires_on && ` · valid till ${shortDate(coupon.expires_on)}`}
            </p>
            <p className="note">
              Used {coupon.used} {coupon.used === 1 ? 'time' : 'times'} · {rupees(coupon.discount_given_paise)} given in
              discounts
            </p>
            <div className="row">
              <button onClick={() => toggle(coupon)}>{coupon.active ? 'Switch off' : 'Switch on'}</button>
              <button className="link" onClick={() => setEditing(coupon.code)}>
                Edit
              </button>
            </div>
          </article>
        ),
      )}
      <CouponForm onDone={refresh} />
    </div>
  )
}
