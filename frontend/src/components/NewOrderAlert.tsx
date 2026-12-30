import type { OwnerOrders } from '../types'
import { useBell } from '../useBell'
import { useLoad } from '../useLoad'
import { SoundButton } from './SoundButton'

// Watches for new orders on every restaurant page and rings until they are answered.
export function NewOrderAlert() {
  const { data } = useLoad<OwnerOrders>('/owner/orders?tab=new&page_size=1', 5000)
  const bell = useBell(data?.counts.new, 'New order received')

  return <SoundButton {...bell} />
}
