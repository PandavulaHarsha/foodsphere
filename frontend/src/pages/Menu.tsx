import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useCart } from '../cart-context'
import { QuantityButtons } from '../components/QuantityButtons'
import { rupees, type Menu as MenuData, type Review } from '../types'
import { useLoad } from '../useLoad'

export function Menu() {
  const { id } = useParams()
  const { data, error } = useLoad<MenuData>(`/restaurants/${encodeURIComponent(id ?? '')}/menu`)
  const { cart, busy, setQuantity } = useCart()
  const [vegOnly, setVegOnly] = useState(false)
  const { data: reviews } = useLoad<Review[]>(`/restaurants/${encodeURIComponent(id ?? '')}/reviews`)

  if (error) return <p className="down">{error}</p>
  if (!data) return <p>Loading...</p>

  const { restaurant, items } = data
  const shown = items.filter((item) => !vegOnly || item.is_veg)

  return (
    <>
      <h1>{restaurant.name}</h1>
      <p className="note">
        {restaurant.description} · ★ {restaurant.rating.toFixed(1)} · {restaurant.delivery_minutes} min
      </p>
      <label className="check">
        <input type="checkbox" checked={vegOnly} onChange={(event) => setVegOnly(event.target.checked)} />
        Veg only
      </label>
      {shown.length === 0 && <p>No veg dishes here.</p>}
      <div className="grid">
        {shown.map((item) => {
          const quantity = cart?.items.find((line) => line.menu_item_id === item.id)?.quantity ?? 0
          return (
            <article key={item.id} className="card">
              <img src={item.image_url} alt={item.name} />
              <div>
                {item.is_bestseller && <span className="badge">Bestseller</span>}
                <h2>{item.name}</h2>
                <p className="note">{item.description}</p>
                <p className={item.is_veg ? 'diet veg' : 'diet nonveg'}>{item.is_veg ? 'Veg' : 'Non-veg'}</p>
                <div className="row">
                  <strong>{rupees(item.price_paise)}</strong>
                  {!item.is_available ? (
                    <span className="note">Not available</span>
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
      <section className="reviews">
        <h2>Reviews</h2>
        {reviews?.length === 0 && <p>No reviews yet.</p>}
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
