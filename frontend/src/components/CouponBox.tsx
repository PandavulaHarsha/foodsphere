import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { useCart } from '../cart-context'

export function CouponBox() {
  const { cart, coupon, applyCoupon } = useCart()
  const [code, setCode] = useState(coupon)
  const toast = useToast()

  // True while the box still shows the code that is in use.
  const applied = !!cart?.coupon_code && code.trim().toUpperCase() === cart.coupon_code

  const submit = (event: FormEvent) => {
    event.preventDefault()
    applyCoupon(code.trim().toUpperCase())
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
          {cart.coupon_code} applied.{' '}
          <button
            className="link"
            onClick={() => {
              applyCoupon('')
              setCode('')
              toast('Coupon removed')
            }}
          >
            Remove
          </button>
        </p>
      )}
    </div>
  )
}
