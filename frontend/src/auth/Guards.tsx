import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext'

// Route guards: signed-out visitors are sent to the right sign-in page.
export function RequireCustomer() {
  const { customer } = useAuth()
  const location = useLocation()
  if (!customer) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}

export function RequireAdmin() {
  const { adminToken } = useAuth()
  if (!adminToken) return <Navigate to="/admin/login" replace />
  return <Outlet />
}
