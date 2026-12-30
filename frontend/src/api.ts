export type Role = 'customer' | 'owner' | 'driver' | 'admin'
export type User = { id: number; name: string; email: string; address: string; role: Role; phone: string }
export type Session = { token: string; user: User }

const TOKEN_KEY = 'foodsphere_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const saveToken = (token: string) => localStorage.setItem(TOKEN_KEY, token)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// The backend sends either one message, or a list of problems with particular fields.
function errorMessage(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((problem) => `${problem.loc.at(-1)}: ${problem.msg}`).join('. ')
  }
  return 'Something went wrong. Please try again.'
}

export async function api<T>(path: string, body?: unknown, method = body === undefined ? 'GET' : 'POST'): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  // A file goes as it is; the browser then writes the right header itself.
  const isFile = body instanceof FormData
  if (body !== undefined && !isFile) headers['Content-Type'] = 'application/json'

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: isFile ? body : body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => {
    throw new ApiError(0, 'Cannot reach the server. Please try again.')
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, errorMessage(data?.detail))
  return data as T
}

export function uploadPhoto<T>(path: string, file: File) {
  const form = new FormData()
  form.append('file', file)
  return api<T>(path, form)
}
