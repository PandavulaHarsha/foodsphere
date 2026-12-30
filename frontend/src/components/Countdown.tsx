import { useEffect, useState } from 'react'

// Matches the time the server allows a restaurant to answer.
const ANSWER_WITHIN_MS = 5 * 60 * 1000

export function Countdown({ since }: { since: string }) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])

  const left = Math.max(0, Math.round((new Date(since).getTime() + ANSWER_WITHIN_MS - now) / 1000))

  return (
    <p className={left < 60 ? 'down' : 'note'}>
      ⏳ Answer within {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}
    </p>
  )
}
