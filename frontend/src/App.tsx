import { ToastProvider } from './ToastProvider'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './AuthProvider'
import { Layout } from './components/Layout'
import { AuthForm } from './pages/AuthForm'
import { CartPage } from './pages/CartPage'
import { Checkout } from './pages/Checkout'
import { Menu } from './pages/Menu'
import { Orders } from './pages/Orders'
import { Profile } from './pages/Profile'
import { Restaurants } from './pages/Restaurants'
import { Status } from './pages/Status'
import './App.css'

function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/status" element={<Status />} />
          <Route
            path="*"
            element={
              <AuthProvider>
                <Routes>
                  <Route element={<Layout />}>
                    <Route path="/" element={<Restaurants />} />
                    <Route path="/restaurants/:id" element={<Menu />} />
                    <Route path="/cart" element={<CartPage />} />
                    <Route path="/checkout" element={<Checkout />} />
                    <Route path="/orders" element={<Orders />} />
                    <Route path="/profile" element={<Profile />} />
                  </Route>
                  <Route path="/login" element={<AuthForm key="login" mode="login" />} />
                  <Route path="/signup" element={<AuthForm key="signup" mode="signup" />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </AuthProvider>
            }
          />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  )
}

export default App
