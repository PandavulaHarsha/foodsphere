import { useState, type FormEvent } from 'react'
import { api, ApiError, type User } from '../api'
import { useAuth } from '../auth-context'

export function Profile() {
  const { user, updateUser } = useAuth()
  const [message, setMessage] = useState({ text: '', ok: true })

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    try {
      updateUser(await api<User>('/auth/me', fields, 'PUT'))
      setMessage({ text: 'Saved.', ok: true })
    } catch (problem) {
      setMessage({ text: (problem as ApiError).message, ok: false })
    }
  }

  return (
    <div className="narrow">
      <h1>Your profile</h1>
      <p className="note">{user?.email}</p>
      <form onSubmit={submit} onChange={() => setMessage({ text: '', ok: true })}>
        <label>
          Name
          <input name="name" required maxLength={100} defaultValue={user?.name} />
        </label>
        <label>
          Saved delivery address
          <textarea name="address" rows={3} maxLength={500} defaultValue={user?.address} />
        </label>
        {message.text && (
          <p className={message.ok ? 'ok' : 'down'} role="status">
            {message.text}
          </p>
        )}
        <button>Save</button>
      </form>
    </div>
  )
}
