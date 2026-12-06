import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { adminReturn, receiveReturn } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { CourierButtons } from '../../components/CourierButtons'
import { TrackingTimeline } from '../../components/TrackingTimeline'
import { btnAccent, btnQuiet, Card, ErrorNote, input, Loading, Row, StatusBadge } from '../../components/ui'
import { formatDateTime, formatRupees, humanize } from '../../lib/format'

// AD-3, AD-4, AD-6: move the pickup along, then check the item at the warehouse: accept (refund starts) or reject.
export function AdminReturnPage() {
  const { rma = '' } = useParams()
  const token = useAuth().adminToken!
  const queryClient = useQueryClient()
  const key = ['admin-return', rma]
  const ret = useQuery({ queryKey: key, queryFn: () => adminReturn(token, rma), refetchInterval: 4000 })
  useSignOutOnAuthError(ret.error, 'admin')
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const receive = useMutation({
    mutationFn: (accept: boolean) => receiveReturn(token, rma, accept, accept ? undefined : reason),
    onSuccess: (updated) => {
      queryClient.setQueryData(key, updated)
      queryClient.invalidateQueries({ queryKey: ['admin-returns'] })
      setRejecting(false)
    },
  })

  if (ret.isPending) return <Loading what="Loading return" />
  if (ret.isError) return <ErrorNote error={ret.error} />
  const data = ret.data
  // Once the courier marks the pickup delivered, the backend accepts it on its own.
  // Until then (status PICKED_UP) staff can check the parcel at the counter: accept or reject.
  const canReceive = data.status === 'PICKED_UP'

  return (
    <div className="flex max-w-4xl flex-col gap-5">
      <div>
        <Link to="/admin/returns" className="text-sm text-soft hover:text-ink">← Returns</Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="font-display text-3xl font-bold">{data.rma_number}</h1>
          <StatusBadge status={data.status} />
        </div>
        <p className="text-sm text-soft">
          Order <Link to={`/admin/orders/${data.order_number}`} className="underline">{data.order_number}</Link> · {data.reason_label} ·
          requested {formatDateTime(data.created_at)}
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="flex flex-col gap-2 text-sm">
          <h2 className="mb-1 font-semibold">Items and refund</h2>
          {data.items.map((item) => (
            <Row key={item.order_item_id} label={`${item.quantity} × ${item.product_name} · ${item.variant}`} value={formatRupees(item.refund_paise)} />
          ))}
          <Row strong label={`Refund · ${data.refund_method === 'STORE_CREDIT' ? 'store credit' : 'original payment'}`} value={formatRupees(data.estimated_refund_paise)} />
          {data.refund_status && <Row label="Refund status" value={<StatusBadge status={data.refund_status} />} />}
        </Card>

        <Card className="flex flex-col gap-2 text-sm">
          <h2 className="mb-1 font-semibold">History</h2>
          {data.timeline.map((entry) => (
            <Row key={`${entry.status}-${entry.at}`} label={`${humanize(entry.status)}${entry.note ? ` · ${entry.note}` : ''}`} value={formatDateTime(entry.at)} />
          ))}
        </Card>
      </div>

      {data.pickup && (
        <Card className="flex flex-col gap-3">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold">Pickup · <span className="font-mono text-sm">{data.pickup.awb}</span></h2>
            <StatusBadge status={data.pickup.status} />
          </div>
          <TrackingTimeline events={data.pickup.events} />
          {['APPROVED', 'PICKED_UP'].includes(data.status) && <CourierButtons token={token} shipment={data.pickup} refreshKey={key} />}
        </Card>
      )}

      {canReceive && (
        <Card className="flex flex-col gap-3">
          <h2 className="font-semibold">Warehouse check</h2>
          <p className="text-sm text-soft">
            Parcel already in hand? Check it is in the condition the customer described, with tags on. If you do nothing,
            it is accepted automatically when the courier marks it delivered.
          </p>
          {!rejecting ? (
            <div className="flex flex-wrap gap-3">
              <button type="button" className={btnAccent} disabled={receive.isPending} onClick={() => receive.mutate(true)}>
                Accept and refund {formatRupees(data.estimated_refund_paise)}
              </button>
              <button type="button" className={btnQuiet} onClick={() => setRejecting(true)}>Reject…</button>
            </div>
          ) : (
            <div className="flex flex-col gap-3">
              <label className="flex flex-col gap-1.5">
                <span className="text-sm font-semibold">Reason (the customer sees this)</span>
                <input className={input} placeholder="Item worn and tags removed" value={reason} onChange={(e) => setReason(e.target.value)} />
              </label>
              <div className="flex flex-wrap gap-3">
                <button type="button" className={btnQuiet} onClick={() => setRejecting(false)}>Back</button>
                <button
                  type="button"
                  className="inline-flex min-h-11 items-center rounded-xl bg-[#C2410C] px-4 font-semibold text-white disabled:opacity-60"
                  disabled={!reason.trim() || receive.isPending}
                  onClick={() => receive.mutate(false)}
                >
                  Reject return
                </button>
              </div>
            </div>
          )}
          <ErrorNote error={receive.error} />
        </Card>
      )}
    </div>
  )
}
