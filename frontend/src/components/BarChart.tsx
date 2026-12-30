import { rupees, type Sales } from '../types'

const weekday = (day: string) => new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { weekday: 'short' })

// One bar for each of the last seven days, with the same numbers in a table.
export function BarChart({ days, unit }: { days: Sales['days']; unit: string }) {
  const highest = Math.max(...days.map((day) => day.value_paise))
  const counted = (count: number) => `${count} ${count === 1 ? unit : unit === 'delivery' ? 'deliveries' : `${unit}s`}`

  if (highest === 0) return <p className="note">Nothing in the last 7 days.</p>

  return (
    <>
      <div className="chart">
        {days.map((day) => (
          <div
            key={day.day}
            className="column"
            tabIndex={0}
            title={`${weekday(day.day)}: ${rupees(day.value_paise)}, ${counted(day.orders)}`}
          >
            <span className="value">{day.value_paise === highest ? rupees(day.value_paise) : ''}</span>
            <span className="bar" style={{ height: `${(day.value_paise / highest) * 100}px` }} />
            <span className="note">{weekday(day.day)}</span>
          </div>
        ))}
      </div>
      <details>
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th>Day</th>
              <th>Count</th>
              <th>Amount</th>
            </tr>
          </thead>
          <tbody>
            {days.map((day) => (
              <tr key={day.day}>
                <td>{weekday(day.day)}</td>
                <td>{day.orders}</td>
                <td>{rupees(day.value_paise)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  )
}
