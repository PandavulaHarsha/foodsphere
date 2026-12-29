import { useToast } from '../toast-context'
import type { FormEvent } from 'react'
import { api, ApiError, type User } from '../api'
import { useAuth } from '../auth-context'

export function Profile() {
  const { user, updateUser } = useAuth()
  const toast = useToast()

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    try {
      updateUser(await api<User>('/auth/me', fields, 'PUT'))
      toast('Your profile is saved')
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
  }

  return (
    <div className="narrow">
      <h1>Your profile</h1>
      <p className="note">{user?.email}</p>
      <form onSubmit={submit}>
        <label>
          Name
          <input name="name" required maxLength={100} defaultValue={user?.name} />
        </label>
        <label>
          Saved delivery address
          <textarea name="address" rows={3} maxLength={500} defaultValue={user?.address} />
        </label>
        <button>Save</button>
      </form>
    </div>
  )
}
