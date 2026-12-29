import { createContext, useContext } from 'react'

// Shows a short message at the bottom of the screen.
export type ShowToast = (message: string, kind?: 'success' | 'error') => void

export const ToastContext = createContext<ShowToast | null>(null)

export function useToast(): ShowToast {
  const toast = useContext(ToastContext)
  if (!toast) throw new Error('useToast must be used inside ToastProvider')
  return toast
}
