import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api, ApiError, type Session } from '../api'
import { useAuth } from '../auth-context'
import { CATEGORY_PHOTOS } from '../categories'
import { homeFor } from '../roles'
import { useToast } from '../toast-context'

export function PartnerSignup() {
  const { user, signIn } = useAuth()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  if (user) return <Navigate to={homeFor(user.role)} replace />

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    setError('')
    setBusy(true)
    try {
      signIn(await api<Session>('/auth/partner', fields))
      toast('Your request has been sent for approval')
    } catch (problem) {
      setError((problem as ApiError).message)
      setBusy(false)
    }
  }

  return (
    <main>
      <p className="brand">FoodSphere</p>
      <h1>Partner with us</h1>
      <p className="note">Add your restaurant. We check every request before customers can see it.</p>
      <form onSubmit={submit} className="order">
        <h2>About you</h2>
        <label>
          Your name
          <input name="name" required maxLength={100} autoComplete="name" />
        </label>
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password
          <input name="password" type="password" required minLength={8} maxLength={128} autoComplete="new-password" />
        </label>
        <h2>About your restaurant</h2>
        <label>
          Restaurant name
          <input name="restaurant_name" required minLength={2} maxLength={100} />
        </label>
        <label>
          Category
          <select name="category" required defaultValue="">
            <option value="" disabled>
              Choose one
            </option>
            {Object.keys(CATEGORY_PHOTOS).map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
        <label>
          Short description
          <textarea name="description" rows={2} required minLength={10} maxLength={500} />
        </label>
        <label>
          Restaurant address
          <textarea name="address" rows={2} required minLength={10} maxLength={500} />
        </label>
        <label>
          Phone
          <input
            name="phone"
            type="tel"
            required
            inputMode="numeric"
            pattern="[0-9]{10}"
            title="10 digits"
            // Anything that is not a digit is left out as it is typed or pasted.
            onInput={(event) => (event.currentTarget.value = event.currentTarget.value.replace(/\D/g, '').slice(0, 10))}
          />
        </label>
        {error && (
          <p className="down" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>{busy ? 'Please wait...' : 'Send for approval'}</button>
      </form>
      <p>
        Already registered? <Link to="/login">Log in</Link>
      </p>
    </main>
  )
}
