import type { FormEvent } from 'react'
import { api, ApiError, type User } from '../api'
import { useAuth } from '../auth-context'
import { Loading } from '../components/Loading'
import { useToast } from '../toast-context'
import type { DriverProfile } from '../types'
import { useLoad } from '../useLoad'

export function DriverAccount() {
  const { data, error } = useLoad<DriverProfile>('/driver/me')
  const { updateUser } = useAuth()
  const toast = useToast()

  const send = async (path: string, body: unknown, message: string, form?: HTMLFormElement) => {
    try {
      await api(path, body, 'PUT')
      toast(message)
      form?.reset()
      // So the name in the menu changes too.
      updateUser(await api<User>('/auth/me'))
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
  }

  const saveDetails = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    send('/driver/me', Object.fromEntries(new FormData(event.currentTarget)), 'Your details are saved')
  }

  const savePassword = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    send('/auth/password', Object.fromEntries(new FormData(form)), 'Your password is changed', form)
  }

  if (error) return <p className="down">{error}</p>
  if (!data) return <Loading />

  return (
    <div className="narrow">
      <h1>Your profile</h1>
      <p className="note">{data.email}</p>
      <form onSubmit={saveDetails} className="order">
        <label>
          Name
          <input name="name" required maxLength={100} defaultValue={data.name} />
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
            defaultValue={data.phone}
            onInput={(event) => (event.currentTarget.value = event.currentTarget.value.replace(/\D/g, '').slice(0, 10))}
          />
        </label>
        <label>
          Vehicle number (optional)
          <input name="vehicle_number" maxLength={20} defaultValue={data.vehicle_number} />
        </label>
        <button>Save details</button>
      </form>
      <form onSubmit={savePassword} className="order">
        <h2>Change password</h2>
        <label>
          Current password
          <input name="current_password" type="password" required maxLength={128} autoComplete="current-password" />
        </label>
        <label>
          New password
          <input
            name="new_password"
            type="password"
            required
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
          />
        </label>
        <button>Change password</button>
      </form>
    </div>
  )
}
