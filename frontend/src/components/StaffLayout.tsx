import { Link, Navigate, NavLink, Outlet } from 'react-router-dom'
import type { Role } from '../api'
import { useAuth } from '../auth-context'
import { ApprovalNotice } from './ApprovalNotice'
import { NewOrderAlert } from './NewOrderAlert'
import { homeFor } from '../roles'
import { useToast } from '../toast-context'

// The frame for restaurant owners, delivery partners and admins. Anyone else is sent to their own pages.
export function StaffLayout({ role }: { role: Exclude<Role, 'customer'> }) {
  const { user, signOut } = useAuth()
  const toast = useToast()

  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role) return <Navigate to={homeFor(user.role)} replace />

  return (
    <>
      <header>
        <Link to={homeFor(role)} className="brand">
          FoodSphere <small>{{ owner: 'Restaurant', driver: 'Delivery', admin: 'Admin' }[role]}</small>
        </Link>
        <nav>
          {role === 'owner' && (
            <>
              <NavLink to="/restaurant" end>
                Orders
              </NavLink>
              <NavLink to="/restaurant/menu">Menu</NavLink>
              <NavLink to="/restaurant/sales">Sales</NavLink>
            </>
          )}
          {role === 'driver' && (
            <>
              <NavLink to="/delivery" end>
                Orders
              </NavLink>
              <NavLink to="/delivery/earnings">Earnings</NavLink>
              <NavLink to="/delivery/profile">Profile</NavLink>
            </>
          )}
          {role === 'admin' && (
            <>
              <NavLink to="/admin" end>
                Restaurants
              </NavLink>
              <NavLink to="/admin/drivers">Delivery</NavLink>
              <NavLink to="/admin/orders">Orders</NavLink>
              <NavLink to="/admin/coupons">Coupons</NavLink>
              <NavLink to="/admin/settings">Amounts</NavLink>
            </>
          )}
          {role === 'owner' && <NewOrderAlert />}
          <span>{user.name}</span>
          <button
            className="link"
            onClick={() => {
              signOut()
              toast('You have been logged out')
            }}
          >
            Log out
          </button>
        </nav>
      </header>
      <main className="wide">
        {role === 'owner' && <ApprovalNotice />}
        <Outlet />
      </main>
    </>
  )
}
