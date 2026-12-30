import { useToast } from '../toast-context'
import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api, ApiError, type Session } from '../api'
import { useAuth } from '../auth-context'
import { homeFor } from '../roles'

export function AuthForm({ mode }: { mode: 'login' | 'signup' }) {
  const { user, signIn } = useAuth()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const isSignup = mode === 'signup'
  const toast = useToast()

  // Also covers the moment just after a successful log in.
  if (user) return <Navigate to={homeFor(user.role)} replace />

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    setError('')
    setBusy(true)
    try {
      const session = await api<Session>(`/auth/${mode}`, fields)
      signIn(session)
      toast(isSignup ? `Welcome to FoodSphere, ${session.user.name}!` : `Welcome back, ${session.user.name}!`)
    } catch (problem) {
      setError((problem as ApiError).message)
      setBusy(false)
    }
  }

  return (
    <main className="auth">
      <section className="auth-art">
        <p className="brand">FoodSphere</p>
        <h1>Good food, a few taps away.</h1>
        <p>From dosa to dessert, brought to your door.</p>
      </section>
      <section className="auth-form">
      <h2>{isSignup ? 'Create your account' : 'Log in'}</h2>
      <form onSubmit={submit}>
        {isSignup && (
          <label>
            Name
            <input name="name" required maxLength={100} autoComplete="name" />
          </label>
        )}
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            required
            minLength={isSignup ? 8 : undefined}
            maxLength={128}
            autoComplete={isSignup ? 'new-password' : 'current-password'}
          />
        </label>
        {error && (
          <p className="down" role="alert">
            {error}
          </p>
        )}
        <button disabled={busy}>{busy ? 'Please wait...' : isSignup ? 'Sign up' : 'Log in'}</button>
      </form>
      <p>
        {isSignup ? (
          <>
            Already have an account? <Link to="/login">Log in</Link>
          </>
        ) : (
          <>
            New here? <Link to="/signup">Create an account</Link>
          </>
        )}
      </p>
      <p className="note">
        Own a restaurant? <Link to="/partner">Partner with us</Link>
        <br />
        Want to deliver? <Link to="/deliver">Deliver with us</Link>
      </p>
      </section>
    </main>
  )
}
