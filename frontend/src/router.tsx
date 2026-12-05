import { Navigate, createBrowserRouter } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AdminLoginPage } from './pages/admin/AdminLoginPage'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OrderPage } from './pages/OrderPage'
import { OrdersPage } from './pages/OrdersPage'
import { TrackPage } from './pages/TrackPage'

// Routes from the HLD "Frontend architecture" table. More arrive with their backlog items.
export const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <Navigate to="/orders" replace /> },
      { path: '/login', element: <LoginPage /> },
      { path: '/orders', element: <OrdersPage /> },
      { path: '/orders/:orderNumber', element: <OrderPage /> },
      { path: '/track', element: <TrackPage /> },
      { path: '/track/:awb', element: <TrackPage /> },
      { path: '/admin/login', element: <AdminLoginPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
