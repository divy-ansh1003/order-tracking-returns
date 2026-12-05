import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

// PU-1: anyone with a tracking number (AWB) can follow one shipment, no sign-in.
// TODO (B-24): load GET /api/v1/track/{awb} and show status + city-level events.
export function TrackPage() {
  const { awb } = useParams()
  const navigate = useNavigate()
  const [input, setInput] = useState(awb ?? '')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    navigate(`/track/${encodeURIComponent(input.trim())}`)
  }

  return (
    <section className="mx-auto max-w-md">
      <h1 className="text-2xl font-semibold">Track a parcel</h1>
      <p className="mt-1 text-sm text-slate-600">Enter the tracking number from your SMS or email.</p>

      <form onSubmit={handleSubmit} className="mt-6 flex gap-2">
        <input
          required
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="SX100045"
          className="w-full rounded-md border border-slate-300 px-3 py-2"
        />
        <button type="submit" className="rounded-md bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700">
          Track
        </button>
      </form>

      {awb && (
        <div className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500">
          Status and tracking events for {awb} will appear here.
        </div>
      )}
    </section>
  )
}
