import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import { OfferBanner } from '../components/OfferBanner'
import { rupees, type Restaurant } from '../types'
import { useLoad } from '../useLoad'

const SORTS: Record<string, { label: string; compare: (a: Restaurant, b: Restaurant) => number }> = {
  recommended: { label: 'Recommended', compare: (a, b) => a.id - b.id },
  rating: { label: 'Rating', compare: (a, b) => b.rating - a.rating },
  time: { label: 'Delivery time', compare: (a, b) => a.delivery_minutes - b.delivery_minutes },
  price: { label: 'Price: low to high', compare: (a, b) => a.starting_price_paise - b.starting_price_paise },
}

export function Restaurants() {
  const [category, setCategory] = useState('')
  const [sort, setSort] = useState('recommended')
  const [favourites, setFavourites] = useState<number[]>([])
  const [onlyFavourites, setOnlyFavourites] = useState(false)
  const [problem, setProblem] = useState('')

  useEffect(() => {
    api<number[]>('/favourites')
      .then(setFavourites)
      .catch((failure: ApiError) => setProblem(failure.message))
  }, [])

  const toggleFavourite = (id: number) => {
    setProblem('')
    api<number[]>(`/favourites/${id}`, undefined, favourites.includes(id) ? 'DELETE' : 'PUT')
      .then(setFavourites)
      .catch((failure: ApiError) => setProblem(failure.message))
  }
  const [search, setSearch] = useState('')
  const { data, error } = useLoad<Restaurant[]>(`/restaurants?q=${encodeURIComponent(search.trim())}`)

  const categories = [...new Set(data?.map((restaurant) => restaurant.category))]
  // A search can remove the chosen category from the results; then show all of them.
  const chosen = categories.includes(category) ? category : ''
  const shown = data
    ?.filter((restaurant) => !chosen || restaurant.category === chosen)
    .filter((restaurant) => !onlyFavourites || favourites.includes(restaurant.id))
    .sort(SORTS[sort].compare)

  return (
    <>
      <OfferBanner />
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
      <div className="filters">
        <div className="chips" role="group" aria-label="Category">
          {['', ...categories].map((name) => (
            <button key={name} className="chip" aria-pressed={chosen === name} onClick={() => setCategory(name)}>
              {name || 'All'}
            </button>
          ))}
          <button className="chip" aria-pressed={onlyFavourites} onClick={() => setOnlyFavourites(!onlyFavourites)}>
            ♥ Favourites
          </button>
        </div>
        <label className="sort">
          Sort by
          <select value={sort} onChange={(event) => setSort(event.target.value)}>
            {Object.entries(SORTS).map(([key, option]) => (
              <option key={key} value={key}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {(error || problem) && <p className="down">{error || problem}</p>}
      {onlyFavourites && shown?.length === 0 && <p>No favourites here yet. Tap a heart to add one.</p>}
      {!data && !error && <p>Loading...</p>}
      {data?.length === 0 && <p>Nothing matches “{search.trim()}”.</p>}
      <div className="grid">
        {shown?.map((restaurant) => (
          <div key={restaurant.id} className="card-wrap">
            <Link to={`/restaurants/${restaurant.id}`} className="card">
              <img src={restaurant.image_url} alt="" />
              <div>
                <h2>{restaurant.name}</h2>
                <p className="note">{restaurant.description}</p>
                <p>
                  <span className="rating">★ {restaurant.rating.toFixed(1)}</span> · {restaurant.delivery_minutes} min · from {rupees(restaurant.starting_price_paise)}
                </p>
                {restaurant.matching_dishes.length > 0 && (
                  <p className="note">Serves: {restaurant.matching_dishes.join(', ')}</p>
                )}
              </div>
            </Link>
            <button
              className="heart"
              aria-label={`Favourite ${restaurant.name}`}
              aria-pressed={favourites.includes(restaurant.id)}
              onClick={() => toggleFavourite(restaurant.id)}
            >
              ♥
            </button>
          </div>
        ))}
      </div>
    </>
  )
}
