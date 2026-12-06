import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { adminOrders, createTestOrder } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { btnAccent, btnPrimary, btnQuiet, Card, ErrorNote, input, Loading, StatusBadge } from '../../components/ui'
import { formatDate, formatRupees, paymentLabel } from '../../lib/format'
import { select, table, tableWrap, td, th } from './adminTable'

const STATUSES = ['', 'CONFIRMED', 'PARTIALLY_SHIPPED', 'SHIPPED', 'PARTIALLY_DELIVERED', 'DELIVERED']
const SKUS = [
  ['SHIRT-BLU-M', 'Cotton shirt · Blue M · ₹1,000'],
  ['SHIRT-BLU-S', 'Cotton shirt · Blue S · ₹1,000'],
  ['JEANS-32', 'Slim jeans · 32 · ₹2,000'],
  ['JEANS-34', 'Slim jeans · 34 · ₹2,000'],
  ['KURTA-M', 'Cotton kurta · White M · ₹1,500'],
  ['INNER-M', 'Innerwear pack · M · ₹500 (not returnable)'],
]

// AD-1: every order, filter by status, search by order number or phone; and a stand-in for checkout.
export function AdminOrdersPage() {
  const token = useAuth().adminToken!
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const orders = useQuery({
    queryKey: ['admin-orders', status, search],
    queryFn: () => adminOrders(token, status, search),
    refetchInterval: 5000,
  })
  useSignOutOnAuthError(orders.error, 'admin')

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-3xl font-bold">Orders</h1>
        <button type="button" className={showForm ? btnQuiet : btnAccent} onClick={() => setShowForm(!showForm)}>
          {showForm ? 'Close' : '+ Create test order'}
        </button>
      </div>

      {showForm && <TestOrderForm token={token} />}

      <div className="flex flex-wrap gap-3">
        <label>
          <span className="sr-only">Status</span>
          <select className={select} value={status} onChange={(e) => setStatus(e.target.value)}>
            {STATUSES.map((value) => (
              <option key={value} value={value}>{value ? value.replace(/_/g, ' ').toLowerCase() : 'All statuses'}</option>
            ))}
          </select>
        </label>
        <label className="min-w-56 flex-1">
          <span className="sr-only">Search</span>
          <input className={`${input} h-11`} placeholder="Search order number or phone" value={search} onChange={(e) => setSearch(e.target.value)} />
        </label>
      </div>

      {orders.isPending && <Loading what="Loading orders" />}
      <ErrorNote error={orders.error} />
      {orders.data && (
        <div className={tableWrap}>
          <table className={table}>
            <thead>
              <tr>
                <th className={th}>Order</th>
                <th className={th}>Placed</th>
                <th className={th}>Items</th>
                <th className={th}>Payment</th>
                <th className={`${th} text-right`}>Total</th>
                <th className={th}>Status</th>
              </tr>
            </thead>
            <tbody>
              {orders.data.items.map((order) => (
                <tr key={order.order_number} className="hover:bg-paper">
                  <td className={td}>
                    <Link to={`/admin/orders/${order.order_number}`} className="font-semibold underline">{order.order_number}</Link>
                  </td>
                  <td className={td}>{formatDate(order.placed_at)}</td>
                  <td className={td}>{order.item_count}</td>
                  <td className={td}>{paymentLabel(order.payment_method)}</td>
                  <td className={`${td} text-right`}>{formatRupees(order.total_paise)}</td>
                  <td className={td}><StatusBadge status={order.status} /></td>
                </tr>
              ))}
              {orders.data.items.length === 0 && (
                <tr><td className={`${td} text-soft`} colSpan={6}>No orders match.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function TestOrderForm({ token }: { token: string }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [phone, setPhone] = useState('9876543210')
  const [payment, setPayment] = useState('UPI')
  const [lines, setLines] = useState([{ sku: 'SHIRT-BLU-M', quantity: 1 }])
  const create = useMutation({
    mutationFn: () => createTestOrder(token, { customer_phone: phone, payment_method: payment, items: lines }),
    onSuccess: (order) => {
      queryClient.invalidateQueries({ queryKey: ['admin-orders'] })
      navigate(`/admin/orders/${order.order_number}`)
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    create.mutate()
  }

  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <p className="text-sm text-soft">Stands in for checkout: creates a paid order for this phone number.</p>
        <div className="flex flex-wrap gap-3">
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Customer phone</span>
            <input className={`${input} h-11 w-48`} required value={phone} onChange={(e) => setPhone(e.target.value)} />
          </label>
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Payment</span>
            <select className={select} value={payment} onChange={(e) => setPayment(e.target.value)}>
              <option value="UPI">UPI</option>
              <option value="CARD">Card</option>
              <option value="COD">Cash on delivery</option>
            </select>
          </label>
        </div>
        {lines.map((line, index) => (
          <div key={index} className="flex flex-wrap items-end gap-3">
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-semibold">Item {index + 1}</span>
              <select
                className={select}
                value={line.sku}
                onChange={(e) => setLines(lines.map((l, i) => (i === index ? { ...l, sku: e.target.value } : l)))}
              >
                {SKUS.map(([sku, label]) => <option key={sku} value={sku}>{label}</option>)}
              </select>
            </label>
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-semibold">Qty</span>
              <input
                className={`${input} h-11 w-20`}
                type="number"
                min={1}
                max={10}
                value={line.quantity}
                onChange={(e) => setLines(lines.map((l, i) => (i === index ? { ...l, quantity: Number(e.target.value) } : l)))}
              />
            </label>
            {lines.length > 1 && (
              <button type="button" className={btnQuiet} onClick={() => setLines(lines.filter((_, i) => i !== index))}>Remove</button>
            )}
          </div>
        ))}
        <div className="flex flex-wrap gap-3">
          <button type="button" className={btnQuiet} onClick={() => setLines([...lines, { sku: 'JEANS-32', quantity: 1 }])}>+ Add item</button>
          <button type="submit" className={btnPrimary} disabled={create.isPending}>
            {create.isPending ? 'Creating…' : 'Create order'}
          </button>
        </div>
        <ErrorNote error={create.error} />
      </form>
    </Card>
  )
}
