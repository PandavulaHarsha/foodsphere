import { useToast } from '../toast-context'
import { useCart } from '../cart-context'
import type { Coupon } from '../types'
import { useLoad } from '../useLoad'

export function OfferBanner() {
  const { data } = useLoad<Coupon[]>('/coupons')
  const { coupon, applyCoupon } = useCart()
  const toast = useToast()

  if (!data?.length) return null

  return (
    <section className="offers" aria-label="Offers">
      {data.map((offer) => (
        <button key={offer.code} aria-pressed={coupon === offer.code} onClick={() => {
            applyCoupon(offer.code)
            toast(`${offer.code} chosen. It applies in your cart.`)
          }}>
          <strong>{offer.title}</strong>
          <span>{coupon === offer.code ? `${offer.code} chosen. See your cart.` : `Tap to use ${offer.code}`}</span>
        </button>
      ))}
    </section>
  )
}
