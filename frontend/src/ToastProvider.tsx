import { useCallback, useRef, useState, type ReactNode } from 'react'
import { ToastContext, type ShowToast } from './toast-context'

type Toast = { id: number; message: string; kind: 'success' | 'error' }

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const nextId = useRef(0)

  const show = useCallback<ShowToast>((message, kind = 'success') => {
    const id = ++nextId.current
    // At most three at once, so they never cover the page.
    setToasts((old) => [...old.slice(-2), { id, message, kind }])
    setTimeout(() => setToasts((old) => old.filter((toast) => toast.id !== id)), 3000)
  }, [])

  return (
    <ToastContext.Provider value={show}>
      {children}
      <div className="toasts" aria-live="polite">
        {toasts.map((toast) => (
          <p key={toast.id} className={`toast ${toast.kind}`}>
            {toast.kind === 'success' ? '✓' : '!'} {toast.message}
          </p>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
