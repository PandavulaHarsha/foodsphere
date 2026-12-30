import { ToastProvider } from './ToastProvider'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './AuthProvider'
import { Layout } from './components/Layout'
import { StaffLayout } from './components/StaffLayout'
import { AdminCoupons } from './pages/AdminCoupons'
import { AdminDrivers } from './pages/AdminDrivers'
import { AdminOrders } from './pages/AdminOrders'
import { AdminRestaurants } from './pages/AdminRestaurants'
import { PartnerSignup } from './pages/PartnerSignup'
import { DriverOrders } from './pages/DriverOrders'
import { DriverAccount } from './pages/DriverAccount'
import { DriverEarnings } from './pages/DriverEarnings'
import { AdminSettings } from './pages/AdminSettings'
import { DriverSignup } from './pages/DriverSignup'
import { OwnerMenu } from './pages/OwnerMenu'
import { OwnerOrders } from './pages/OwnerOrders'
import { OwnerSales } from './pages/OwnerSales'
import { BillPage } from './pages/BillPage'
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
                    <Route path="/orders/:id/bill" element={<BillPage />} />
                    <Route path="/profile" element={<Profile />} />
                  </Route>
                  <Route element={<StaffLayout role="owner" />}>
                    <Route path="/restaurant" element={<OwnerOrders />} />
                    <Route path="/restaurant/menu" element={<OwnerMenu />} />
                    <Route path="/restaurant/sales" element={<OwnerSales />} />
                  </Route>
                  <Route element={<StaffLayout role="driver" />}>
                    <Route path="/delivery" element={<DriverOrders />} />
                    <Route path="/delivery/earnings" element={<DriverEarnings />} />
                    <Route path="/delivery/profile" element={<DriverAccount />} />
                  </Route>
                  <Route element={<StaffLayout role="admin" />}>
                    <Route path="/admin/drivers" element={<AdminDrivers />} />
                    <Route path="/admin" element={<AdminRestaurants />} />
                    <Route path="/admin/orders" element={<AdminOrders />} />
                    <Route path="/admin/coupons" element={<AdminCoupons />} />
                    <Route path="/admin/settings" element={<AdminSettings />} />
                  </Route>
                  <Route path="/partner" element={<PartnerSignup />} />
                  <Route path="/deliver" element={<DriverSignup />} />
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
