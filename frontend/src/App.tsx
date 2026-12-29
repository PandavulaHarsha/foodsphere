import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './AuthProvider'
import { AuthForm } from './pages/AuthForm'
import { Home } from './pages/Home'
import { Status } from './pages/Status'
import './App.css'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/status" element={<Status />} />
        <Route
          path="*"
          element={
            <AuthProvider>
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/login" element={<AuthForm key="login" mode="login" />} />
                <Route path="/signup" element={<AuthForm key="signup" mode="signup" />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AuthProvider>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App
