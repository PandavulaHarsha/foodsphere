import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'

function Stars({ label, value, onChange }: { label: string; value: number; onChange: (stars: number) => void }) {
  return (
    <div role="group" aria-label={label}>
      <span className="note">{label}</span>
      {[1, 2, 3, 4, 5].map((star) => (
        <button
          type="button"
          key={star}
          className="star"
          aria-label={`${star} star${star > 1 ? 's' : ''}`}
          aria-pressed={star <= value}
          onClick={() => onChange(star)}
        >
          ★
        </button>
      ))}
    </div>
  )
}

export function RateOrder({ id, driver, onDone }: { id: number; driver: string; onDone: () => void }) {
  const [stars, setStars] = useState(0)
  const [driverStars, setDriverStars] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const comment = new FormData(event.currentTarget).get('comment')
    setBusy(true)
    try {
      await api(`/orders/${id}/review`, { stars, comment, driver_stars: driverStars || null })
      toast('Thanks for your rating!')
      onDone()
    } catch (problem) {
      setError((problem as ApiError).message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="rate">
      <Stars label="Food" value={stars} onChange={setStars} />
      {driver && <Stars label={`Delivery by ${driver}`} value={driverStars} onChange={setDriverStars} />}
      <input name="comment" aria-label="Review" placeholder="Write a review (optional)" maxLength={500} />
      {error && <p className="down">{error}</p>}
      <button disabled={busy || stars === 0}>Submit rating</button>
    </form>
  )
}
