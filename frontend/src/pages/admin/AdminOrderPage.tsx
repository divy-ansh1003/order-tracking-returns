import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { adminOrder, packShipment } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { CourierButtons } from '../../components/CourierButtons'
import { ShipmentCard } from '../../components/ShipmentCard'
import { btnAccent, Card, ErrorNote, Loading, StatusBadge } from '../../components/ui'
import { formatDate, formatRupees, paymentLabel } from '../../lib/format'
import { table, tableWrap, td, th } from './adminTable'

// AD-2, AD-3: pack items into a parcel (one AWB each), then move each parcel along.
export function AdminOrderPage() {
  const { orderNumber = '' } = useParams()
  const token = useAuth().adminToken!
  const queryClient = useQueryClient()
  const key = ['admin-order', orderNumber]
  const order = useQuery({ queryKey: key, queryFn: () => adminOrder(token, orderNumber), refetchInterval: 5000 })
  useSignOutOnAuthError(order.error, 'admin')
  const [packing, setPacking] = useState<Record<number, number>>({})
  const pack = useMutation({
    mutationFn: () =>
      packShipment(
        token,
        orderNumber,
        Object.entries(packing)
          .filter(([, quantity]) => quantity > 0)
          .map(([id, quantity]) => ({ order_item_id: Number(id), quantity })),
      ),
    onSuccess: () => {
      setPacking({})
      queryClient.invalidateQueries({ queryKey: key })
    },
  })

  if (order.isPending) return <Loading what="Loading order" />
  if (order.isError) return <ErrorNote error={order.error} />
  const data = order.data
  const names = new Map(data.items.map((item) => [item.order_item_id, `${item.product_name} (${item.variant})`]))
  const unpacked = data.items.some((item) => item.packed_quantity < item.quantity)
  const chosen = Object.values(packing).some((quantity) => quantity > 0)

  return (
    <div className="flex flex-col gap-5">
      <div>
        <Link to="/admin/orders" className="text-sm text-soft hover:text-ink">← Orders</Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="font-display text-3xl font-bold">{data.order_number}</h1>
          <StatusBadge status={data.status} />
        </div>
        <p className="text-sm text-soft">
          {data.customer_name ?? 'Customer'} · {data.customer_phone_masked}
          {data.city ? ` · ${data.city}` : ''} · placed {formatDate(data.placed_at)} · {paymentLabel(data.payment_method)} ·{' '}
          {formatRupees(data.totals.total_paise)}
        </p>
      </div>

      <section className="flex flex-col gap-3">
        <h2 className="font-semibold">Items</h2>
        <div className={tableWrap}>
          <table className={table}>
            <thead>
              <tr>
                <th className={th}>Item</th>
                <th className={th}>SKU</th>
                <th className={th}>Ordered</th>
                <th className={th}>Packed</th>
                <th className={th}>Pack now</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((item) => {
                const left = item.quantity - item.packed_quantity
                return (
                  <tr key={item.order_item_id}>
                    <td className={td}>
                      {item.product_name} · {item.variant}
                      {!item.returnable && <span className="ml-2 text-xs text-soft">(not returnable)</span>}
                    </td>
                    <td className={`${td} font-mono text-xs`}>{item.sku}</td>
                    <td className={td}>{item.quantity}</td>
                    <td className={td}>{item.packed_quantity}</td>
                    <td className={td}>
                      {left > 0 ? (
                        <label>
                          <span className="sr-only">Quantity of {item.product_name} to pack</span>
                          <select
                            className="h-10 rounded-lg border border-line bg-white px-2"
                            value={packing[item.order_item_id] ?? 0}
                            onChange={(e) => setPacking({ ...packing, [item.order_item_id]: Number(e.target.value) })}
                          >
                            {Array.from({ length: left + 1 }, (_, n) => <option key={n} value={n}>{n}</option>)}
                          </select>
                        </label>
                      ) : (
                        <span className="text-soft">All packed</span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {unpacked && (
          <div className="flex flex-wrap items-center gap-3">
            <button type="button" className={btnAccent} disabled={!chosen || pack.isPending} onClick={() => pack.mutate()}>
              {pack.isPending ? 'Packing…' : 'Pack into a new parcel'}
            </button>
            <span className="text-sm text-soft">Gets its own tracking number. The customer is texted when it ships.</span>
          </div>
        )}
        <ErrorNote error={pack.error} />
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="font-semibold">Parcels</h2>
        {data.shipments.length === 0 && <Card><p className="text-sm text-soft">Nothing packed yet.</p></Card>}
        <div className="grid gap-4 lg:grid-cols-2">
          {data.shipments.map((shipment, index) => (
            <ShipmentCard key={shipment.awb} shipment={shipment} title={`Parcel ${index + 1}`} itemNames={names}>
              <CourierButtons token={token} shipment={shipment} refreshKey={key} />
            </ShipmentCard>
          ))}
        </div>
      </section>

      {data.returns.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="font-semibold">Returns</h2>
          {data.returns.map((ret) => (
            <Link key={ret.rma_number} to={`/admin/returns/${ret.rma_number}`} className="flex items-center justify-between rounded-xl border border-line bg-white px-4 py-3 hover:border-ink">
              <span className="text-sm"><b>{ret.rma_number}</b> · {formatRupees(ret.estimated_refund_paise)}</span>
              <StatusBadge status={ret.status} />
            </Link>
          ))}
        </section>
      )}
    </div>
  )
}
