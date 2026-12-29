import { useEffect, useState, type ReactNode } from 'react'
import { api, ApiError, clearToken, getToken, saveToken, type Session, type User } from './api'
import { AuthContext } from './auth-context'

// Remembers who is logged in, including after the page is refreshed.
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(() => getToken() !== null)
  const [problem, setProblem] = useState('')

  useEffect(() => {
    if (!getToken()) return
    api<User>('/auth/me')
      .then(setUser)
      .catch((error: ApiError) => {
        if (error.status === 401) clearToken()
        else setProblem('Cannot reach the server. Please refresh the page.')
      })
      .finally(() => setLoading(false))
  }, [])

  const signIn = (session: Session) => {
    saveToken(session.token)
    setUser(session.user)
    setProblem('')
  }

  const signOut = () => {
    clearToken()
    setUser(null)
  }

  if (loading) return <main>Loading...</main>
  if (problem) return <main className="down">{problem}</main>
  return <AuthContext.Provider value={{ user, signIn, signOut, updateUser: setUser }}>{children}</AuthContext.Provider>
}
