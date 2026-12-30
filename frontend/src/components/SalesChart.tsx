import { BarChart } from './BarChart'
import { Loading } from './Loading'
import { rupees, type Sales } from '../types'
import { useLoad } from '../useLoad'

export function SalesChart({ path }: { path: string }) {
  const { data, error } = useLoad<Sales>(path, 15000)

  if (error) return <p className="down">{error}</p>
  if (!data) return <Loading cards={1} />

  const week = data.days.reduce((total, day) => total + day.value_paise, 0)

  return (
    <>
      <section className="order">
        <h2>Order value, last 7 days</h2>
        <p className="note">{rupees(week)} in total</p>
        <BarChart days={data.days} unit="order" />
      </section>
      <section className="order">
        <h2>Best selling dishes</h2>
        {data.top_dishes.length === 0 && <p className="note">Nothing sold yet.</p>}
        <ol>
          {data.top_dishes.map((dish) => (
            <li key={dish.name}>
              {dish.name} <span className="note">· {dish.quantity} sold</span>
            </li>
          ))}
        </ol>
      </section>
    </>
  )
}
