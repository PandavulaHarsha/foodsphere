import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { Restaurant } from '../types'
import { useLoad } from '../useLoad'

export function Restaurants() {
  const [search, setSearch] = useState('')
  const { data, error } = useLoad<Restaurant[]>(`/restaurants?q=${encodeURIComponent(search.trim())}`)

  return (
    <>
      <h1>Restaurants</h1>
      <input
        type="search"
        className="search"
        aria-label="Search restaurants or dishes"
        placeholder="Search restaurants or dishes"
        value={search}
        maxLength={50}
        onChange={(event) => setSearch(event.target.value)}
      />
      {error && <p className="down">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data?.length === 0 && <p>Nothing matches “{search.trim()}”.</p>}
      <div className="grid">
        {data?.map((restaurant) => (
          <Link key={restaurant.id} to={`/restaurants/${restaurant.id}`} className="card">
            <img src={restaurant.image_url} alt="" />
            <div>
              <h2>{restaurant.name}</h2>
              <p className="note">{restaurant.description}</p>
              <p>
                <span className="rating">★ {restaurant.rating.toFixed(1)}</span> · {restaurant.delivery_minutes} min
              </p>
              {restaurant.matching_dishes.length > 0 && (
                <p className="note">Serves: {restaurant.matching_dishes.join(', ')}</p>
              )}
            </div>
          </Link>
        ))}
      </div>
    </>
  )
}
