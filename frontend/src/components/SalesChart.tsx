import { Loading } from './Loading'
import { rupees, type Sales } from '../types'
import { useLoad } from '../useLoad'

const weekday = (day: string) => new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { weekday: 'short' })

export function SalesChart({ path }: { path: string }) {
  const { data, error } = useLoad<Sales>(path, 15000)

  if (error) return <p className="down">{error}</p>
  if (!data) return <Loading cards={1} />

  const highest = Math.max(...data.days.map((day) => day.value_paise))
  const week = data.days.reduce((total, day) => total + day.value_paise, 0)

  return (
    <>
      <section className="order">
        <h2>Order value, last 7 days</h2>
        <p className="note">{rupees(week)} in total</p>
        {highest === 0 ? (
          <p className="note">No orders in the last 7 days.</p>
        ) : (
          <div className="chart">
            {data.days.map((day) => (
              <div
                key={day.day}
                className="column"
                tabIndex={0}
                title={`${weekday(day.day)}: ${rupees(day.value_paise)}, ${day.orders} ${day.orders === 1 ? 'order' : 'orders'}`}
              >
                <span className="value">{day.value_paise === highest ? rupees(day.value_paise) : ''}</span>
                <span className="bar" style={{ height: `${(day.value_paise / highest) * 100}px` }} />
                <span className="note">{weekday(day.day)}</span>
              </div>
            ))}
          </div>
        )}
        <details>
          <summary>Show as a table</summary>
          <table>
            <thead>
              <tr>
                <th>Day</th>
                <th>Orders</th>
                <th>Value</th>
              </tr>
            </thead>
            <tbody>
              {data.days.map((day) => (
                <tr key={day.day}>
                  <td>{weekday(day.day)}</td>
                  <td>{day.orders}</td>
                  <td>{rupees(day.value_paise)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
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
