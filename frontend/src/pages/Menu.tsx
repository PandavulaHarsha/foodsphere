import { Loading } from '../components/Loading'
import { EmptyState } from '../components/EmptyState'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useCart } from '../cart-context'
import { QuantityButtons } from '../components/QuantityButtons'
import { rupees, SECTIONS, type Menu as MenuData, type Review } from '../types'
import { useLoad } from '../useLoad'

export function Menu() {
  const { id } = useParams()
  const { data, error } = useLoad<MenuData>(`/restaurants/${encodeURIComponent(id ?? '')}/menu`)
  const { cart, busy, setQuantity } = useCart()
  const [vegOnly, setVegOnly] = useState(false)
  const { data: reviews } = useLoad<Review[]>(`/restaurants/${encodeURIComponent(id ?? '')}/reviews`)

  if (error)
    return (
      <EmptyState icon="🍽️" title="We could not open this menu" text={error}>
        <Link to="/" className="button">
          Back to restaurants
        </Link>
      </EmptyState>
    )
  if (!data) return <Loading grid cards={6} />

  const { restaurant, items } = data
  const shown = items.filter((item) => !vegOnly || item.is_veg)

  return (
    <>
      <section className="cover" style={{ backgroundImage: `url(${restaurant.image_url})` }}>
        <div>
          <h1>{restaurant.name}</h1>
          <p>{restaurant.description}</p>
          <p>
            <span className="score">{restaurant.rating ? `★ ${restaurant.rating.toFixed(1)}` : 'New'}</span> {restaurant.delivery_minutes} min ·{' '}
            {restaurant.category}
          </p>
        </div>
      </section>
      {!restaurant.is_open && (
        <p className="notice" role="status">
          <strong>Closed right now.</strong> You can look at the menu and order when it opens.
        </p>
      )}
      <label className="check">
        <input type="checkbox" checked={vegOnly} onChange={(event) => setVegOnly(event.target.checked)} />
        Veg only
      </label>
      {shown.length === 0 && (
        <EmptyState icon="🥗" title="No veg dishes here" text="Untick “Veg only” to see the whole menu." />
      )}
      {SECTIONS.filter((section) => shown.some((item) => item.section === section)).map((section) => (
        <section key={section}>
          <h2 className="section-title">{section}</h2>
          <div className="grid">
            {shown.filter((item) => item.section === section).map((item) => {
          const quantity = cart?.items.find((line) => line.menu_item_id === item.id)?.quantity ?? 0
          return (
            <article key={item.id} className="card dish">
              <div className="photo">
                <img src={item.image_url} alt={item.name} loading="lazy" />
              </div>
              <div className="body">
                {item.is_bestseller && <span className="badge">Bestseller</span>}
                <h3>{item.name}</h3>
                <p className="note">{item.description}</p>
                <p className={item.is_veg ? 'diet veg' : 'diet nonveg'}>{item.is_veg ? 'Veg' : 'Non-veg'}</p>
                <div className="row">
                  <strong>{rupees(item.price_paise)}</strong>
                  {!item.is_available || !restaurant.is_open ? (
                    <span className="note">{item.is_available ? 'Closed' : 'Not available'}</span>
                  ) : quantity > 0 ? (
                    <QuantityButtons id={item.id} name={item.name} quantity={quantity} />
                  ) : (
                    <button disabled={busy || !cart} onClick={() => setQuantity(item.id, 1)}>
                      Add
                    </button>
                  )}
                </div>
              </div>
            </article>
          )
            })}
          </div>
        </section>
      ))}
      {cart && cart.items.length > 0 && (
        <Link to="/cart" className="cartbar">
          <span>
            {cart.items.reduce((total, line) => total + line.quantity, 0)} in cart · {rupees(cart.item_total_paise)}
          </span>
          <strong>View cart →</strong>
        </Link>
      )}
      <section className="reviews">
        <h2>Reviews</h2>
        {reviews?.length === 0 && (
          <EmptyState icon="⭐" title="No reviews yet" text="Order from here and be the first to rate it." />
        )}
        <ul className="summary">
          {reviews?.map((review, index) => (
            <li key={index}>
              <span className="rating">★ {review.stars}</span> <strong>{review.author_name}</strong>
              {review.comment && <p>{review.comment}</p>}
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
