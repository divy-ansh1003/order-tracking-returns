import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'

// CT-1: guest lookup with order number + phone.
// TODO (B-07): call POST /api/v1/track, store the guest token, then navigate.
export function TrackPage() {
  const navigate = useNavigate()
  const [orderNumber, setOrderNumber] = useState('')
  const [phone, setPhone] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    navigate(`/orders/${encodeURIComponent(orderNumber.trim())}`)
  }

  return (
    <section className="mx-auto max-w-md">
      <h1 className="text-2xl font-semibold">Track your order</h1>
      <p className="mt-1 text-sm text-slate-600">
        Enter your order number and the phone number used at checkout.
      </p>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4 rounded-lg border border-slate-200 bg-white p-5">
        <label className="block">
          <span className="text-sm font-medium">Order number</span>
          <input
            required
            value={orderNumber}
            onChange={(e) => setOrderNumber(e.target.value)}
            placeholder="ORD-10023"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium">Phone number</span>
          <input
            required
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="98765 43210"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
          />
        </label>
        <button type="submit" className="w-full rounded-md bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700">
          Track order
        </button>
      </form>
    </section>
  )
}
