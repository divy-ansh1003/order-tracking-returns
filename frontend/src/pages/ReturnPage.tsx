import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { cancelReturn, myReturn } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { TrackingTimeline } from '../components/TrackingTimeline'
import { btnQuiet, Card, ErrorNote, Loading, StatusBadge } from '../components/ui'
import { formatDateTime, formatRupees, humanize } from '../lib/format'

const STEPS = ['APPROVED', 'PICKED_UP', 'RECEIVED', 'REFUNDED']
const STEP_LABEL: Record<string, string> = {
  APPROVED: 'Approved, pickup booked',
  PICKED_UP: 'Picked up',
  RECEIVED: 'At our warehouse',
  REFUNDED: 'Refunded',
}

// CU-8: where the return and the money are, with cancel before pickup.
export function ReturnPage() {
  const { rma = '' } = useParams()
  const token = useAuth().customer!.token
  const queryClient = useQueryClient()
  const ret = useQuery({ queryKey: ['return', rma], queryFn: () => myReturn(token, rma), refetchInterval: 4000 })
  useSignOutOnAuthError(ret.error, 'customer')
  const cancel = useMutation({
    mutationFn: () => cancelReturn(token, rma),
    onSuccess: (updated) => {
      queryClient.setQueryData(['return', rma], updated)
      queryClient.invalidateQueries({ queryKey: ['order', updated.order_number] })
    },
  })

  if (ret.isPending) return <Loading what="Loading your return" />
  if (ret.isError) return <ErrorNote error={ret.error} />
  const data = ret.data
  const reached = new Set(data.timeline.map((entry) => entry.status))
  const ended = ['REJECTED', 'CANCELLED'].includes(data.status)

  return (
    <div className="flex flex-col gap-4">
      <div>
        <Link to={`/orders/${data.order_number}`} className="text-sm text-soft hover:text-ink">
          ← Order {data.order_number}
        </Link>
        <h1 className="mt-1 font-display text-2xl font-bold">Return {data.rma_number}</h1>
      </div>

      <div className="grid items-start gap-4 lg:grid-cols-2 lg:gap-6">
        <div className="flex flex-col gap-4">
          <Card className="flex flex-col gap-3">
            <div className="flex items-center justify-between gap-3">
              <span className="text-sm text-soft">
                {data.refund_status === 'SUCCESS' ? 'Refunded' : 'Refund'}{' '}
                {data.refund_method === 'STORE_CREDIT' ? 'as store credit' : 'to your original payment'}
              </span>
              <StatusBadge status={data.status} />
            </div>
            <p className="font-display text-3xl font-bold">{formatRupees(data.estimated_refund_paise)}</p>
            {data.items.map((item) => (
              <p key={item.order_item_id} className="text-sm text-soft">
                {item.quantity} × {item.product_name} · {item.variant} · {data.reason_label}
              </p>
            ))}
          </Card>

          {!ended && (
            <Card>
              <ol aria-label="Return progress" className="flex flex-col gap-3">
                {STEPS.map((step) => {
                  const done = reached.has(step)
                  const when = data.timeline.find((entry) => entry.status === step)?.at
                  return (
                    <li key={step} className="flex items-center gap-3">
                      <span
                        aria-hidden="true"
                        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm font-bold ${done ? 'bg-ink text-paper' : 'border-2 border-line text-soft'}`}
                      >
                        {done ? '✓' : ''}
                      </span>
                      <span className={done ? 'font-semibold' : 'text-soft'}>
                        {STEP_LABEL[step]}
                        {when && <span className="block text-xs font-normal text-soft">{formatDateTime(when)}</span>}
                      </span>
                      <span className="sr-only">{done ? 'done' : 'not yet'}</span>
                    </li>
                  )
                })}
              </ol>
            </Card>
          )}

          {ended && (
            <Card>
              <p className="text-sm">
                {data.status === 'CANCELLED'
                  ? 'You cancelled this return. The item can be returned again while its window is open.'
                  : `Not accepted: ${data.timeline.at(-1)?.note ?? 'see the message we sent you'}.`}
              </p>
            </Card>
          )}
        </div>
        <div className="flex flex-col gap-4">
          {data.pickup && (
            <Card className="flex flex-col gap-3">
              <div className="flex items-center justify-between gap-3">
                <h2 className="font-semibold">Courier pickup</h2>
                <StatusBadge
                  status={data.pickup.status}
                  label={data.pickup.status === 'CREATED' ? 'Booked' : undefined}
                />
              </div>
              <p className="text-xs text-soft">
                {data.pickup.courier} · <span className="font-mono">{data.pickup.awb}</span>
              </p>
              <TrackingTimeline events={data.pickup.events} />
            </Card>
          )}

          <details className="rounded-2xl border border-line bg-white p-4 text-sm">
            <summary className="cursor-pointer font-semibold">Full history</summary>
            <ul className="mt-3 flex flex-col gap-2">
              {data.timeline.map((entry) => (
                <li key={`${entry.status}-${entry.at}`} className="flex justify-between gap-3">
                  <span>
                    {humanize(entry.status)}
                    {entry.note ? ` · ${entry.note}` : ''}
                  </span>
                  <span className="shrink-0 text-soft">{formatDateTime(entry.at)}</span>
                </li>
              ))}
            </ul>
          </details>
        </div>
      </div>

      <ErrorNote error={cancel.error} />
      {data.can_cancel && (
        <button
          type="button"
          className={`${btnQuiet} md:self-start`}
          disabled={cancel.isPending}
          onClick={() => cancel.mutate()}
        >
          {cancel.isPending ? 'Cancelling…' : 'Cancel this return'}
        </button>
      )}
    </div>
  )
}
