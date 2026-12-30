import type { OwnerRestaurant } from '../types'
import { useLoad } from '../useLoad'

// Tells an owner whether customers can see the restaurant yet.
export function ApprovalNotice() {
  const { data } = useLoad<OwnerRestaurant>('/owner/restaurant', 5000)

  if (!data || (data.status === 'approved' && data.dishes > 0)) return null

  return (
    <div className={`notice narrow ${data.status}`} role="status">
      {data.status === 'pending' && (
        <>
          <strong>Waiting for approval.</strong> You can add your dishes now. Customers will see {data.name} once it is
          approved.
        </>
      )}
      {data.status === 'rejected' && (
        <>
          <strong>Your restaurant is not on the site.</strong> Reason: {data.reject_reason}
        </>
      )}
      {data.status === 'approved' && (
        <>
          <strong>You are approved.</strong> Add at least one dish so customers can see {data.name}.
        </>
      )}
    </div>
  )
}
