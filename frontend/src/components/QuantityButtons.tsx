import { useCart } from '../cart-context'

export function QuantityButtons({ id, name, quantity }: { id: number; name: string; quantity: number }) {
  const { busy, setQuantity } = useCart()

  return (
    <span className="quantity">
      <button aria-label={`Remove one ${name}`} disabled={busy} onClick={() => setQuantity(id, quantity - 1)}>
        −
      </button>
      <span>{quantity}</span>
      <button
        aria-label={`Add one ${name}`}
        disabled={busy || quantity >= 20}
        onClick={() => setQuantity(id, quantity + 1)}
      >
        +
      </button>
    </span>
  )
}
