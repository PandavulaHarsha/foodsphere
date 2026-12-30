import type { Role } from './api'

// The first page each kind of user sees.
export const homeFor = (role: Role) => ({ customer: '/', owner: '/restaurant', driver: '/delivery', admin: '/admin' })[role]
