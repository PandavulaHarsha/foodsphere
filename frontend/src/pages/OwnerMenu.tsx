import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { useToast } from '../toast-context'
import { rupees, type MenuItem, type OwnerMenu as Menu } from '../types'
import { useLoad } from '../useLoad'

function DishForm({ dish, onDone, onCancel }: { dish?: MenuItem; onDone: () => void; onCancel: () => void }) {
  const toast = useToast()
  const [busy, setBusy] = useState(false)

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const body = {
      name: form.get('name'),
      description: form.get('description'),
      price_paise: Math.round(Number(form.get('price')) * 100),
      is_veg: form.has('veg'),
      is_bestseller: form.has('bestseller'),
      is_available: dish?.is_available ?? true,
    }
    setBusy(true)
    try {
      await api(dish ? `/owner/menu/${dish.id}` : '/owner/menu', body, dish ? 'PUT' : 'POST')
      toast(dish ? 'Dish saved' : 'Dish added to your menu')
      onDone()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="order">
      <h2>{dish ? `Edit ${dish.name}` : 'Add a dish'}</h2>
      <label>
        Dish name
        <input name="name" required maxLength={100} defaultValue={dish?.name} />
      </label>
      <label>
        Description
        <textarea name="description" rows={2} maxLength={300} defaultValue={dish?.description} />
      </label>
      <label>
        Price (₹)
        <input
          name="price"
          type="number"
          required
          min={1}
          max={10000}
          step="0.01"
          defaultValue={dish ? dish.price_paise / 100 : undefined}
        />
      </label>
      <label className="check">
        <input name="veg" type="checkbox" defaultChecked={dish?.is_veg ?? true} />
        Vegetarian
      </label>
      <label className="check">
        <input name="bestseller" type="checkbox" defaultChecked={dish?.is_bestseller} />
        Show as bestseller
      </label>
      <div className="row">
        <button disabled={busy}>{busy ? 'Saving...' : 'Save dish'}</button>
        <button type="button" className="link" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export function OwnerMenu() {
  const { data, error, refresh } = useLoad<Menu>('/owner/menu')
  const toast = useToast()
  // The id of the dish being edited, 'new' while adding one, or null.
  const [editing, setEditing] = useState<number | 'new' | null>(null)
  const [busy, setBusy] = useState(false)

  const done = () => {
    setEditing(null)
    refresh()
  }

  const toggle = async (dish: MenuItem) => {
    setBusy(true)
    try {
      await api(`/owner/menu/${dish.id}`, { ...dish, is_available: !dish.is_available }, 'PUT')
      toast(dish.is_available ? `${dish.name} is marked sold out` : `${dish.name} is available again`)
      refresh()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  return (
    <div className="narrow">
      <div className="row">
        <h1>Your menu</h1>
        {editing !== 'new' && <button onClick={() => setEditing('new')}>Add a dish</button>}
      </div>
      {error && (
        <p className="down" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <p>Loading...</p>}
      {editing === 'new' && <DishForm onDone={done} onCancel={() => setEditing(null)} />}
      {data?.items.map((dish) =>
        editing === dish.id ? (
          <DishForm key={dish.id} dish={dish} onDone={done} onCancel={() => setEditing(null)} />
        ) : (
          <article key={dish.id} className="order">
            <div className="row">
              <h3>{dish.name}</h3>
              <strong>{rupees(dish.price_paise)}</strong>
            </div>
            <p className={dish.is_veg ? 'diet veg' : 'diet nonveg'}>{dish.is_veg ? 'Veg' : 'Non-veg'}</p>
            {!dish.is_available && <p className="down">Sold out</p>}
            <div className="row">
              <button disabled={busy} onClick={() => toggle(dish)}>
                {dish.is_available ? 'Mark sold out' : 'Mark available'}
              </button>
              <button className="link" onClick={() => setEditing(dish.id)}>
                Edit
              </button>
            </div>
          </article>
        ),
      )}
    </div>
  )
}
