import { useEffect, useState } from 'react'
import { api, ApiError } from './api'

// Fetches data for a page. `refreshMs` asks again at that interval.
export function useLoad<T>(path: string, refreshMs?: number) {
  const [result, setResult] = useState<{ path: string; data?: T; error: string }>({ path, error: '' })

  const [version, setVersion] = useState(0)

  useEffect(() => {
    let current = true
    const load = () =>
      api<T>(path)
        .then((data) => current && setResult({ path, data, error: '' }))
        .catch(
          (problem: ApiError) =>
            current &&
            setResult((old) => ({ path, data: old.path === path ? old.data : undefined, error: problem.message })),
        )
    load()
    const timer = refreshMs ? setInterval(load, refreshMs) : undefined
    return () => {
      current = false
      clearInterval(timer)
    }
  }, [path, refreshMs, version])

  return { data: result.data, error: result.error, refresh: () => setVersion((v) => v + 1) }
}
