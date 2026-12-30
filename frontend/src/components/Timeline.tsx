import type { Order } from '../types'

const STEPS = [
  { status: 'Placed', icon: '🧾', text: 'Order placed' },
  { status: 'Preparing', icon: '👩‍🍳', text: 'The restaurant is preparing your food' },
  { status: 'Ready for pickup', icon: '🛍️', text: 'Food is packed and ready' },
  { status: 'Out for delivery', icon: '🛵', text: 'On the way to you' },
  { status: 'Delivered', icon: '🎉', text: 'Delivered' },
]

const STOPPED: Record<string, { icon: string; text: string }> = {
  Cancelled: { icon: '✖️', text: 'Cancelled' },
  Rejected: { icon: '✖️', text: 'The restaurant could not take this order' },
  'Not answered': { icon: '⌛', text: "The restaurant didn't respond, so the order was cancelled" },
}

const time = (at?: string) =>
  at ? new Date(at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' }) : ''

export function Timeline({ order }: { order: Order }) {
  // The last time each status was reached.
  const reached = new Map(order.history.map((event) => [event.status, event.at]))
  const now = STEPS.findIndex((step) => step.status === order.status)
  const stopped = STOPPED[order.status]
  const steps = stopped
    ? [STEPS[0], { status: order.status, ...stopped }]
    : // Once delivered, only the finished list is worth showing.
      STEPS

  return (
    <ol className="timeline" aria-label={`Status: ${order.status}`}>
      {steps.map((step, index) => {
        const state = stopped ? 'done' : index < now || order.status === 'Delivered' ? 'done' : index === now ? 'now' : ''
        return (
          <li key={step.status} className={state}>
            <span className="dot" aria-hidden="true">
              {step.icon}
            </span>
            <span className="what">{step.text}</span>
            <span className="note">{state && time(reached.get(step.status))}</span>
          </li>
        )
      })}
    </ol>
  )
}
