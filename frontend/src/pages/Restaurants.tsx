import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { CATEGORY_PHOTOS } from '../categories'
import { OfferBanner } from '../components/OfferBanner'
import { Pagination } from '../components/Pagination'
import { rupees, type RestaurantPage } from '../types'
import { useLoad } from '../useLoad'

const SORTS = { recommended: 'Recommended', rating: 'Rating', time: 'Delivery time', price: 'Price: low to high' }

export function Restaurants() {
  // Kept in the address bar, so "Back" returns to the same page and filters.
  const [params, setParams] = useSearchParams()
  const search = params.get('q') ?? ''
  const category = params.get('category') ?? ''
  const sort = params.get('sort') ?? 'recommended'
  const onlyFavourites = params.get('favourites') === 'true'
  const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1)

  // Changing a filter goes back to the first page.
  const change = (name: string, value: string) => {
    setParams(
      (old) => {
        const next = new URLSearchParams(old)
        if (value) next.set(name, value)
        else next.delete(name)
        if (name !== 'page') next.delete('page')
        return next
      },
      { replace: name === 'q' },
    )
  }

  const [favourites, setFavourites] = useState<number[]>([])
  const [problem, setProblem] = useState('')

  const query = new URLSearchParams({ q: search.trim(), category, sort, page: String(page) })
  if (onlyFavourites) query.set('favourites', 'true')
  const { data, error, refresh } = useLoad<RestaurantPage>(`/restaurants?${query}`)

  useEffect(() => {
    api<number[]>('/favourites')
      .then(setFavourites)
      .catch((failure: ApiError) => setProblem(failure.message))
  }, [])

  const toggleFavourite = (id: number) => {
    setProblem('')
    api<number[]>(`/favourites/${id}`, undefined, favourites.includes(id) ? 'DELETE' : 'PUT')
      .then((ids) => {
        setFavourites(ids)
        if (onlyFavourites) refresh()
      })
      .catch((failure: ApiError) => setProblem(failure.message))
  }

  return (
    <>
      <section className="hero">
        <h1>Hungry? We’ve got you.</h1>
        <p>Order from your favourite kitchens in a few taps.</p>
        <input
          type="search"
          aria-label="Search restaurants or dishes"
          placeholder="Search for biryani, dosa, pizza..."
          value={search}
          maxLength={50}
          onChange={(event) => change('q', event.target.value)}
        />
      </section>

      <OfferBanner />

      <h2 className="section-title">What’s on your mind?</h2>
      <div className="categories" role="group" aria-label="Category">
        {Object.entries(CATEGORY_PHOTOS).map(([name, photo]) => (
          <button key={name} aria-pressed={category === name} onClick={() => change('category', category === name ? '' : name)}>
            <img src={photo} alt="" />
            <span>{name}</span>
          </button>
        ))}
      </div>

      <div className="filters">
        <h2 className="section-title">
          {category ? `${category} restaurants` : 'All restaurants'}
          {data && <small> ({data.total})</small>}
        </h2>
        <div className="tools">
          <button
            className="chip"
            aria-pressed={onlyFavourites}
            onClick={() => change('favourites', onlyFavourites ? '' : 'true')}
          >
            ♥ Favourites
          </button>
          <label className="sort">
            Sort by
            <select value={sort} onChange={(event) => change('sort', event.target.value)}>
              {Object.entries(SORTS).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {(error || problem) && <p className="down">{error || problem}</p>}
      {!data && !error && <p>Loading...</p>}
      {data?.total === 0 && (
        <p>{onlyFavourites ? 'No favourites here yet. Tap a heart to add one.' : 'Nothing matches your search.'}</p>
      )}

      <div className="grid">
        {data?.items.map((restaurant) => (
          <div key={restaurant.id} className="card-wrap">
            <Link to={`/restaurants/${restaurant.id}`} className="card">
              <div className="photo">
                <img src={restaurant.image_url} alt="" loading="lazy" />
                <span className="time">{restaurant.delivery_minutes} min</span>
              </div>
              <div className="body">
                <div className="row">
                  <h3>{restaurant.name}</h3>
                  <span className="score">★ {restaurant.rating.toFixed(1)}</span>
                </div>
                <p className="note">{restaurant.description}</p>
                <p className="note">
                  {restaurant.category} · from {rupees(restaurant.starting_price_paise)}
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
      {data && <Pagination page={page} pages={data.pages} onChange={(next) => change('page', String(next))} />}
    </>
  )
}
