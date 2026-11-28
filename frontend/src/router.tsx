import { createBrowserRouter } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AdminLoginPage } from './pages/admin/AdminLoginPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OrderPage } from './pages/OrderPage'
import { TrackPage } from './pages/TrackPage'

export const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <TrackPage /> },
      { path: '/orders/:orderNumber', element: <OrderPage /> },
      { path: '/admin/login', element: <AdminLoginPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
