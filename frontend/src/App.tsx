import { useEffect, useState } from 'react'
import './App.css'

type Health = { backend: string; database: string }

const unreachable: Health = { backend: 'down', database: 'unknown' }

function App() {
  const [health, setHealth] = useState<Health | null>(null)

  useEffect(() => {
    fetch('/api/health')
      .then((response) => (response.ok ? response.json() : unreachable))
      .then(setHealth)
      .catch(() => setHealth(unreachable))
  }, [])

  const label = (value?: string) =>
    value === undefined ? 'Checking...' : value === 'ok' ? 'OK' : value === 'down' ? 'Down' : 'Unknown'

  return (
    <main>
      <h1>FoodSphere</h1>
      <p className={health?.backend}>Backend: {label(health?.backend)}</p>
      <p className={health?.database}>Database: {label(health?.database)}</p>
    </main>
  )
}

export default App
