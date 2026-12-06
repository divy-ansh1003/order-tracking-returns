import type { ReactNode } from 'react'
import type { Shipment } from '../api/types'
import { formatDate, formatDateTime } from '../lib/format'
import { TrackingTimeline } from './TrackingTimeline'
import { StatusBadge } from './ui'

type Props = {
  shipment: Shipment
  title: string
  itemNames: Map<number, string>
  children?: ReactNode // e.g. the return button, or the admin's courier buttons
}

// One parcel: what's inside, its tracking number, a status line and the timeline.
export function ShipmentCard({ shipment, title, itemNames, children }: Props) {
  const failed = shipment.status === 'DELIVERY_FAILED'
  const lastFailure = [...shipment.events].reverse().find((e) => e.code === 'DELIVERY_FAILED')
  const contents = shipment.items
    .map((line) => `${line.quantity} × ${itemNames.get(line.order_item_id) ?? 'item'}`)
    .join(', ')

  return (
    <section
      aria-label={title}
      className={`flex flex-col gap-3.5 rounded-2xl bg-white p-4 ${failed ? 'border-2 border-[#C2410C]' : 'border border-line'}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-semibold">{title}</h2>
          <p className="text-sm text-soft">{contents}</p>
        </div>
        <StatusBadge status={shipment.status} />
      </div>

      {failed && (
        <p className="rounded-xl bg-[#FDE2D3] px-3.5 py-3 text-sm text-[#7C2D12]">
          <b>{lastFailure?.note ?? 'Delivery failed'}.</b> Attempt {shipment.attempts} of 3. We’ll try again on the
          next working day.
        </p>
      )}

      <p className="text-xs text-soft">
        {shipment.courier} · <span className="font-mono">{shipment.awb}</span>
        {shipment.delivered_at
          ? ` · delivered ${formatDateTime(shipment.delivered_at)}`
          : shipment.promised_date
            ? ` · expected by ${formatDate(shipment.promised_date)}`
            : ''}
      </p>

      <TrackingTimeline events={shipment.events} />
      {children}
    </section>
  )
}
