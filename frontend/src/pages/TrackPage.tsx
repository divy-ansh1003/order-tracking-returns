import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { publicTracking } from '../api/endpoints'
import { TrackingTimeline } from '../components/TrackingTimeline'
import { btnPrimary, Card, ErrorNote, input, Loading, StatusBadge } from '../components/ui'
import { formatDate, formatDateTime } from '../lib/format'

// PU-1: anyone with a tracking number can follow one parcel. No name, phone or address.
export function TrackPage() {
  const { awb } = useParams()
  const navigate = useNavigate()
  const [value, setValue] = useState(awb ?? '')
  const tracking = useQuery({
    queryKey: ['track', awb],
    queryFn: () => publicTracking(awb!),
    enabled: Boolean(awb),
    refetchInterval: 5000,
    retry: false,
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    navigate(`/track/${encodeURIComponent(value.trim().toUpperCase())}`)
  }

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Track a parcel</h1>
      <form onSubmit={submit} className="flex gap-2">
        <label className="flex-1">
          <span className="sr-only">Tracking number</span>
          <input className={input} required placeholder="SX100045" value={value} onChange={(e) => setValue(e.target.value)} />
        </label>
        <button type="submit" className={btnPrimary}>Track</button>
      </form>
      {awb && tracking.isPending && <Loading />}
      <ErrorNote error={tracking.error} />
      {tracking.data && (
        <Card className="flex flex-col gap-3">
          <div className="flex items-center justify-between gap-3">
            <span className="font-mono font-semibold">{tracking.data.awb}</span>
            <StatusBadge status={tracking.data.status} />
          </div>
          <p className="text-xs text-soft">
            {tracking.data.courier}
            {tracking.data.delivered_at
              ? ` · delivered ${formatDateTime(tracking.data.delivered_at)}`
              : tracking.data.promised_date
                ? ` · expected by ${formatDate(tracking.data.promised_date)}`
                : ''}
          </p>
          <TrackingTimeline events={tracking.data.events} />
        </Card>
      )}
    </div>
  )
}
