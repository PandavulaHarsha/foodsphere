import type { FormEvent } from 'react'
import { api, ApiError } from '../api'
import { Loading } from '../components/Loading'
import { useToast } from '../toast-context'
import type { Amounts } from '../types'
import { useLoad } from '../useLoad'

const FIELDS = [
  { name: 'delivery_fee_paise', label: 'Delivery fee the customer pays (₹)', max: 1000 },
  { name: 'free_delivery_from_paise', label: 'Free delivery when food costs at least (₹)', max: 100000 },
  { name: 'driver_pay_paise', label: 'Delivery partner earns for each delivery (₹)', max: 1000 },
] as const

export function AdminSettings() {
  const { data, error } = useLoad<Amounts>('/admin/settings')
  const toast = useToast()

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const body = Object.fromEntries(FIELDS.map((field) => [field.name, Math.round(Number(form.get(field.name)) * 100)]))
    try {
      await api('/admin/settings', body, 'PUT')
      toast('Saved. New orders use these amounts.')
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
  }

  if (error) return <p className="down">{error}</p>
  if (!data) return <Loading cards={1} />

  return (
    <div className="narrow">
      <h1>Delivery amounts</h1>
      <p className="note">Changes apply from now on. Past orders and earnings stay as they were.</p>
      <form onSubmit={save} className="order">
        {FIELDS.map((field) => (
          <label key={field.name}>
            {field.label}
            <input
              name={field.name}
              type="number"
              required
              min={0}
              max={field.max}
              step="0.01"
              defaultValue={data[field.name] / 100}
            />
          </label>
        ))}
        <button>Save</button>
      </form>
    </div>
  )
}
