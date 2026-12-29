import { Navigate } from 'react-router-dom'
import { useAuth } from '../auth-context'

export function Home() {
  const { user, signOut } = useAuth()

  if (!user) return <Navigate to="/login" replace />

  return (
    <main>
      <h1>FoodSphere</h1>
      <p>Welcome, {user.name}.</p>
      <p className="note">Restaurants are coming next.</p>
      <button onClick={signOut}>Log out</button>
    </main>
  )
}
