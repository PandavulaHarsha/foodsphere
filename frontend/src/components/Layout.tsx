import { useToast } from '../toast-context'
import { Link, Navigate, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth-context'
import { useCart } from '../cart-context'
import { homeFor } from '../roles'
import { CartProvider } from '../CartProvider'

function Header() {
  const { user, signOut } = useAuth()
  const { cart } = useCart()
  const toast = useToast()
  const count = cart?.items.reduce((total, line) => total + line.quantity, 0) ?? 0

  return (
    <>
      <header>
        <Link to="/" className="brand">
          FoodSphere
        </Link>
        <nav>
          <NavLink to="/" end>
            Restaurants
          </NavLink>
          <NavLink to="/cart">Cart ({count})</NavLink>
          <NavLink to="/orders">My orders</NavLink>
          <NavLink to="/profile">{user?.name}</NavLink>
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
    </>
  )
}

// The frame around every page that needs a logged-in user.
export function Layout() {
  const { user } = useAuth()

  if (!user) return <Navigate to="/login" replace />
  if (user.role !== 'customer') return <Navigate to={homeFor(user.role)} replace />

  return (
    <CartProvider>
      <Header />
      <main className="wide">
        <Outlet />
      </main>
      <footer>FoodSphere · Good food, delivered · Photos from Unsplash</footer>
    </CartProvider>
  )
}
