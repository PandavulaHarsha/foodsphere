import type { Coupon } from '../types'
import { useLoad } from '../useLoad'

// One row that scrolls sideways, so any number of offers takes the same space.
export function OfferBanner() {
  const { data } = useLoad<Coupon[]>('/coupons')

  if (!data?.length) return null

  return (
    <section className="offers" aria-label="Offers">
      {data.map((offer) => (
        <div key={offer.code} className="offer">
          <strong>{offer.title}</strong>
          <span>Use {offer.code} in your cart</span>
        </div>
      ))}
    </section>
  )
}
