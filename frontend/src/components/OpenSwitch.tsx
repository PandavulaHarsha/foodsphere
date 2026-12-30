import { useState } from 'react'
import { api, ApiError } from '../api'
import { useToast } from '../toast-context'
import type { OwnerRestaurant } from '../types'
import { useLoad } from '../useLoad'

// Lets the owner stop new orders outside opening hours.
export function OpenSwitch() {
  const { data, refresh } = useLoad<OwnerRestaurant>('/owner/restaurant')
  const toast = useToast()
  const [busy, setBusy] = useState(false)

  if (!data) return null

  const flip = async () => {
    setBusy(true)
    try {
      await api('/owner/restaurant/open', { is_open: !data.is_open }, 'PUT')
      toast(data.is_open ? 'You are closed. No new orders will arrive.' : 'You are open for orders')
      refresh()
    } catch (problem) {
      toast((problem as ApiError).message, 'error')
    }
    setBusy(false)
  }

  return (
    <button className={data.is_open ? 'switch on' : 'switch'} role="switch" aria-checked={data.is_open} disabled={busy} onClick={flip}>
      <span aria-hidden="true" />
      {data.is_open ? 'Open for orders' : 'Closed'}
    </button>
  )
}
