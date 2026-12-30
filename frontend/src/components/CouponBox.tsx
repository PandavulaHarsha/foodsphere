import { useState, type FormEvent } from 'react'
import { useCart } from '../cart-context'
import { useToast } from '../toast-context'
import { rupees, shortDate, type CartCoupon } from '../types'
import { useLoad } from '../useLoad'

function CouponList({ onPick, onClose }: { onPick: (code: string) => void; onClose: () => void }) {
  const { cart, coupon } = useCart()
  const { data, error } = useLoad<CartCoupon[]>('/cart/coupons')

  return (
    <div className="overlay sheet-back" onClick={onClose}>
      <div className="sheet" role="dialog" aria-label="Coupons" onClick={(event) => event.stopPropagation()}>
        <div className="row">
          <h2>Coupons for you</h2>
          <button className="link" onClick={onClose}>
            Close
          </button>
        </div>
        {error && <p className="down">{error}</p>}
        {!data && !error && <p>Loading...</p>}
        {data?.length === 0 && <p className="note">There are no coupons right now.</p>}
        {data?.map((offer) => {
          const applied = coupon === offer.code && cart?.coupon_code === offer.code
          return (
            <article key={offer.code} className={offer.problem ? 'ticket off' : 'ticket'}>
              <div>
                <strong className="ticket-code">{offer.code}</strong>
                <p>{offer.title}</p>
                {offer.problem ? (
                  <p className="down">{offer.problem}</p>
                ) : (
                  <p className="ok">You save {rupees(offer.discount_paise)} on this order</p>
                )}
                {offer.expires_on && <p className="note">Valid till {shortDate(offer.expires_on)}</p>}
              </div>
              <button
                className={applied ? 'applied' : ''}
                disabled={applied || !!offer.problem}
                onClick={() => onPick(offer.code)}
              >
                {applied ? '✓ Applied' : 'Apply'}
              </button>
            </article>
          )
        })}
      </div>
    </div>
  )
}

export function CouponBox() {
  const { cart, coupon, applyCoupon } = useCart()
  const [code, setCode] = useState(coupon)
  const [open, setOpen] = useState(false)
  const toast = useToast()
  // True while the box still shows the code that is in use.
  const applied = !!cart?.coupon_code && code.trim().toUpperCase() === cart.coupon_code

  const choose = (next: string) => {
    setCode(next)
    applyCoupon(next)
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    choose(code.trim().toUpperCase())
  }

  return (
    <div className="coupon">
      <form onSubmit={submit} className="row">
        <input
          aria-label="Coupon code"
          placeholder="Coupon code"
          value={code}
          maxLength={20}
          onChange={(event) => setCode(event.target.value)}
        />
        <button className={applied ? 'applied' : ''} disabled={applied || !code.trim()}>
          {applied ? '✓ Applied' : 'Apply'}
        </button>
      </form>
      {cart?.coupon_error && (
        <p className="down" role="alert">
          {cart.coupon_error}
        </p>
      )}
      {cart?.coupon_code && (
        <p className="ok">
          You save {rupees(cart.discount_paise)} with {cart.coupon_code}.{' '}
          <button
            className="link"
            onClick={() => {
              choose('')
              toast('Coupon removed')
            }}
          >
            Remove
          </button>
        </p>
      )}
      <button type="button" className="all-coupons" onClick={() => setOpen(true)}>
        🏷️ View all coupons <span aria-hidden="true">›</span>
      </button>
      {open && (
        <CouponList
          onClose={() => setOpen(false)}
          onPick={(next) => {
            choose(next)
            setOpen(false)
            toast(`${next} applied`)
          }}
        />
      )}
    </div>
  )
}
