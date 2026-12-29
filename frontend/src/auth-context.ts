import { createContext, useContext } from 'react'
import type { Session, User } from './api'

type Auth = {
  user: User | null
  signIn: (session: Session) => void
  signOut: () => void
  updateUser: (user: User) => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside AuthProvider')
  return auth
}
