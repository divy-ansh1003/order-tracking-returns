import type { TrackingEvent } from '../api/types'
import { formatDateTime, humanize } from '../lib/format'

// Newest event first, like a delivery app. A failed attempt is drawn in orange with its reason.
export function TrackingTimeline({ events }: { events: TrackingEvent[] }) {
  if (events.length === 0) {
    return <p className="text-sm text-soft">Packed. Waiting for the courier to pick it up.</p>
  }
  const newestFirst = [...events].reverse()
  return (
    <ol aria-label="Tracking timeline" className="flex flex-col">
      {newestFirst.map((event, index) => {
        const failed = event.code === 'DELIVERY_FAILED' || event.code.startsWith('RTO')
        const last = index === newestFirst.length - 1
        return (
          <li key={`${event.code}-${event.at}`} className="flex gap-3">
            <div className="flex w-4 flex-col items-center" aria-hidden="true">
              <span className={`mt-1 h-3 w-3 rounded-full ${failed ? 'bg-[#C2410C]' : index === 0 ? 'bg-accent ring-4 ring-accent/25' : 'bg-ink'}`} />
              {!last && <span className="w-0.5 flex-1 bg-line" />}
            </div>
            <div className={last ? '' : 'pb-4'}>
              <p className={`text-sm font-semibold ${failed ? 'text-[#7C2D12]' : ''}`}>{humanize(event.code)}</p>
              <p className="text-xs text-soft">
                {[event.city, formatDateTime(event.at)].filter(Boolean).join(' · ')}
              </p>
              {event.note && <p className="mt-0.5 text-xs text-[#7C2D12]">{event.note}</p>}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
