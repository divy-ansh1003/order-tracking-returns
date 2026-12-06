import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { myOrder, returnOptions } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { ShipmentCard } from '../components/ShipmentCard'
import { btnPrimary, Card, ErrorNote, Loading, Row, StatusBadge } from '../components/ui'
import { formatDate, formatRupees, paymentLabel } from '../lib/format'

// CU-3, CU-8: each parcel with its tracking timeline, the order's returns and the payment.
export function OrderPage() {
  const { orderNumber = '' } = useParams()
  const token = useAuth().customer!.token
  // Refreshes every 4 s, so courier events from the admin window appear on their own.
  const order = useQuery({
    queryKey: ['order', orderNumber],
    queryFn: () => myOrder(token, orderNumber),
    refetchInterval: 4000,
  })
  const options = useQuery({
    queryKey: ['return-options', orderNumber],
    queryFn: () => returnOptions(token, orderNumber),
    refetchInterval: 4000,
  })
  useSignOutOnAuthError(order.error, 'customer')

  if (order.isPending) return <Loading what="Loading your order" />
  if (order.isError) return <ErrorNote error={order.error} />
  const data = order.data

  const names = new Map(data.items.map((item) => [item.order_item_id, `${item.product_name} (${item.variant})`]))
  const returnable = options.data?.items.filter((item) => item.returnable_quantity > 0) ?? []
  const lastReturnDay = returnable
    .map((item) => item.return_by)
    .filter((day): day is string => day !== null)
    .sort()
    .at(-1)
  const delivered = data.shipments.filter((s) => s.status === 'DELIVERED').length
  const returnCta =
    returnable.length > 0 ? (
      <div className="flex items-center justify-between gap-3 rounded-2xl border border-line bg-white p-4">
        <span className="text-sm">
          Return items{' '}
          {lastReturnDay ? (
            <>
              by <b>{formatDate(lastReturnDay)}</b>
            </>
          ) : null}
        </span>
        <Link to={`/orders/${data.order_number}/return`} className={btnPrimary}>
          Return items
        </Link>
      </div>
    ) : null

  return (
    <div className="flex flex-col gap-4">
      <div>
        <Link to="/orders" className="text-sm text-soft hover:text-ink">
          ← Your orders
        </Link>
        <h1 className="mt-1 font-display text-2xl font-bold">Order {data.order_number}</h1>
        <p className="text-sm text-soft">
          Placed {formatDate(data.placed_at)} · {formatRupees(data.totals.total_paise)} ·{' '}
          {paymentLabel(data.payment_method)}
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <StatusBadge status={data.status} />
        {data.shipments.length > 0 && (
          <span className="text-sm text-soft">
            {delivered} of {data.shipments.length} {data.shipments.length === 1 ? 'parcel' : 'parcels'} delivered
          </span>
        )}
      </div>

      {/* Phone: one column. Laptop: parcels on the left, actions and money on the right. */}
      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_360px] lg:gap-6">
        <div className="flex flex-col gap-4">
          {returnCta && <div className="lg:hidden">{returnCta}</div>}

          {data.shipments.length === 0 && (
            <Card>
              <p className="text-sm text-soft">
                We’re packing your order. You’ll get a tracking number as soon as it ships.
              </p>
            </Card>
          )}

          <div className="grid gap-4 xl:grid-cols-2">
            {data.shipments.map((shipment, index) => (
              <ShipmentCard key={shipment.awb} shipment={shipment} title={`Parcel ${index + 1}`} itemNames={names} />
            ))}
          </div>
        </div>

        <aside className="flex flex-col gap-4 lg:sticky lg:top-6">
          {returnCta && <div className="hidden lg:block">{returnCta}</div>}

          {data.returns.length > 0 && (
            <Card className="flex flex-col gap-3">
              <h2 className="font-semibold">Returns</h2>
              {data.returns.map((ret) => (
                <Link
                  key={ret.rma_number}
                  to={`/returns/${ret.rma_number}`}
                  className="flex items-center justify-between gap-3 rounded-xl bg-paper px-3.5 py-3 hover:bg-paper-2"
                >
                  <span className="text-sm">
                    <b>{ret.rma_number}</b> · refund {formatRupees(ret.estimated_refund_paise)}
                  </span>
                  <StatusBadge status={ret.status} />
                </Link>
              ))}
            </Card>
          )}

          <Card className="flex flex-col gap-2 text-sm">
            <h2 className="mb-1 font-semibold">Payment</h2>
            <Row label="Items" value={formatRupees(data.totals.subtotal_paise)} />
            {data.totals.discount_paise > 0 && (
              <Row label="Coupon" value={`−${formatRupees(data.totals.discount_paise)}`} />
            )}
            <Row label="Tax (18%)" value={formatRupees(data.totals.tax_paise)} />
            <Row label="Shipping" value={formatRupees(data.totals.shipping_paise)} />
            <Row
              strong
              label={`Paid by ${paymentLabel(data.payment_method)}`}
              value={formatRupees(data.totals.total_paise)}
            />
          </Card>
        </aside>
      </div>
    </div>
  )
}
