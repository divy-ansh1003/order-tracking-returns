import { useMutation, useQueryClient } from '@tanstack/react-query'
import { simulateEvent } from '../api/endpoints'
import type { Shipment } from '../api/types'
import { btnPrimary, btnQuiet, ErrorNote } from './ui'

const FINAL = ['DELIVERED', 'RTO_DELIVERED']
const NEXT_LABEL: Record<string, string> = {
  CREATED: 'Courier picks up',
  PICKED_UP: 'In transit',
  IN_TRANSIT: 'Out for delivery',
  OUT_FOR_DELIVERY: 'Delivered',
  DELIVERY_FAILED: 'Try again: out for delivery',
  RTO_IN_TRANSIT: 'Back at warehouse',
}

// Plays the courier for one parcel. Each click goes through the real signed webhook.
export function CourierButtons({ token, shipment, refreshKey }: { token: string; shipment: Shipment; refreshKey: unknown[] }) {
  const queryClient = useQueryClient()
  const send = useMutation({
    mutationFn: (code?: string) => simulateEvent(token, shipment.awb, code),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: refreshKey }),
  })
  if (FINAL.includes(shipment.status)) return null
  const pickup = shipment.purpose === 'RETURN_PICKUP'

  return (
    <div className="flex flex-col gap-2 border-t border-line pt-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-soft">Courier simulator</p>
      <div className="flex flex-wrap gap-2">
        <button type="button" className={btnPrimary} disabled={send.isPending} onClick={() => send.mutate(undefined)}>
          Next event: {pickup && shipment.status === 'OUT_FOR_DELIVERY' ? 'Reached warehouse' : NEXT_LABEL[shipment.status] ?? 'next'}
        </button>
        {shipment.status === 'OUT_FOR_DELIVERY' && !pickup && (
          <button type="button" className={btnQuiet} disabled={send.isPending} onClick={() => send.mutate('DELIVERY_FAILED')}>
            Delivery failed
          </button>
        )}
        {shipment.status === 'DELIVERY_FAILED' && (
          <button type="button" className={btnQuiet} disabled={send.isPending} onClick={() => send.mutate('RTO_IN_TRANSIT')}>
            Send back to warehouse (RTO)
          </button>
        )}
      </div>
      <ErrorNote error={send.error} />
    </div>
  )
}
