import { Link, Navigate, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth-context'
import { useCart } from '../cart-context'
import { CartProvider } from '../CartProvider'

function Header() {
  const { user, signOut } = useAuth()
  const { cart, error } = useCart()
  const count = cart?.items.reduce((total, line) => total + line.quantity, 0) ?? 0

  return (
    <>
      <p className="banner">Demo app: no real payment is taken and no food is delivered.</p>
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
          <button className="link" onClick={signOut}>
            Log out
          </button>
        </nav>
      </header>
      {error && (
        <p className="toast down" role="alert">
          {error}
        </p>
      )}
    </>
  )
}

// The frame around every page that needs a logged-in user.
export function Layout() {
  const { user } = useAuth()

  if (!user) return <Navigate to="/login" replace />

  return (
    <CartProvider>
      <Header />
      <main className="wide">
        <Outlet />
      </main>
      <footer>FoodSphere · A demo app with made-up restaurants · Photos from Unsplash</footer>
    </CartProvider>
  )
}
