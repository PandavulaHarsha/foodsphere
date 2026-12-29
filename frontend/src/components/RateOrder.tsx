import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'

export function RateOrder({ id, onDone }: { id: number; onDone: () => void }) {
  const [stars, setStars] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const comment = new FormData(event.currentTarget).get('comment')
    setBusy(true)
    try {
      await api(`/orders/${id}/review`, { stars, comment })
      toast('Thanks for your rating!')
      onDone()
    } catch (problem) {
      setError((problem as ApiError).message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="rate">
      <div role="group" aria-label="Your rating">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            type="button"
            key={value}
            className="star"
            aria-label={`${value} star${value > 1 ? 's' : ''}`}
            aria-pressed={value <= stars}
            onClick={() => setStars(value)}
          >
            ★
          </button>
        ))}
      </div>
      <input name="comment" aria-label="Review" placeholder="Write a review (optional)" maxLength={500} />
      {error && <p className="down">{error}</p>}
      <button disabled={busy || stars === 0}>Submit rating</button>
    </form>
  )
}
