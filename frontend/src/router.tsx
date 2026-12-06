import { Navigate, createBrowserRouter } from 'react-router-dom'
import { RequireAdmin, RequireCustomer } from './auth/Guards'
import { AdminLayout } from './components/AdminLayout'
import { CustomerLayout } from './components/CustomerLayout'
import { AccountPage } from './pages/AccountPage'
import { AdminLoginPage } from './pages/admin/AdminLoginPage'
import { AdminMessagesPage } from './pages/admin/AdminMessagesPage'
import { AdminOrderPage } from './pages/admin/AdminOrderPage'
import { AdminOrdersPage } from './pages/admin/AdminOrdersPage'
import { AdminRefundsPage } from './pages/admin/AdminRefundsPage'
import { AdminReturnPage } from './pages/admin/AdminReturnPage'
import { AdminReturnsPage } from './pages/admin/AdminReturnsPage'
import { LoginPage } from './pages/LoginPage'
import { MessagesPage } from './pages/MessagesPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OrderPage } from './pages/OrderPage'
import { OrdersPage } from './pages/OrdersPage'
import { ReturnFlowPage } from './pages/ReturnFlowPage'
import { ReturnPage } from './pages/ReturnPage'
import { TrackPage } from './pages/TrackPage'

// Customer app (phone-sized) and the admin panel (wide), each with its own sign-in.
export const router = createBrowserRouter([
  {
    element: <CustomerLayout />,
    children: [
      { path: '/', element: <Navigate to="/orders" replace /> },
      { path: '/login', element: <LoginPage /> },
      { path: '/track', element: <TrackPage /> },
      { path: '/track/:awb', element: <TrackPage /> },
      {
        element: <RequireCustomer />,
        children: [
          { path: '/orders', element: <OrdersPage /> },
          { path: '/orders/:orderNumber', element: <OrderPage /> },
          { path: '/orders/:orderNumber/return', element: <ReturnFlowPage /> },
          { path: '/returns/:rma', element: <ReturnPage /> },
          { path: '/messages', element: <MessagesPage /> },
          { path: '/account', element: <AccountPage /> },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
  { path: '/admin/login', element: <AdminLoginPage /> },
  {
    element: <RequireAdmin />,
    children: [
      {
        element: <AdminLayout />,
        children: [
          { path: '/admin', element: <Navigate to="/admin/orders" replace /> },
          { path: '/admin/orders', element: <AdminOrdersPage /> },
          { path: '/admin/orders/:orderNumber', element: <AdminOrderPage /> },
          { path: '/admin/returns', element: <AdminReturnsPage /> },
          { path: '/admin/returns/:rma', element: <AdminReturnPage /> },
          { path: '/admin/refunds', element: <AdminRefundsPage /> },
          { path: '/admin/messages', element: <AdminMessagesPage /> },
        ],
      },
    ],
  },
])
