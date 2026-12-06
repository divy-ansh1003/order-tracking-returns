import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { myOrders } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { ErrorNote, Loading, StatusBadge } from '../components/ui'
import { formatDate, formatRupees, paymentLabel } from '../lib/format'

// CU-2: all of Priya's orders, newest first.
export function OrdersPage() {
  const { customer } = useAuth()
  const token = customer!.token
  const orders = useQuery({ queryKey: ['orders'], queryFn: () => myOrders(token), refetchInterval: 5000 })
  useSignOutOnAuthError(orders.error, 'customer')

  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Your orders</h1>
      {orders.isPending && <Loading what="Loading your orders" />}
      <ErrorNote error={orders.error} />
      {orders.data?.length === 0 && <p className="text-soft">No orders yet.</p>}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {orders.data?.map((order) => (
          <Link
            key={order.order_number}
            to={`/orders/${order.order_number}`}
            className="flex flex-col gap-3 rounded-2xl border border-line bg-white p-4 hover:border-ink"
          >
            <div className="flex items-center justify-between gap-3">
              <span className="font-semibold">{order.order_number}</span>
              <StatusBadge status={order.status} />
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-soft">
                {order.item_count} {order.item_count === 1 ? 'item' : 'items'} · placed {formatDate(order.placed_at)} ·{' '}
                {paymentLabel(order.payment_method)}
              </span>
              <span className="font-semibold">{formatRupees(order.total_paise)}</span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
