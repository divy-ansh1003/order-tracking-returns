import { Link, useParams } from 'react-router-dom'

// CT-2, CT-3, CT-4: order detail, timeline, items and return eligibility.
// TODO (B-09, B-16): load GET /api/v1/orders/{orderNumber} with the guest token.
export function OrderPage() {
  const { orderNumber } = useParams()

  return (
    <section>
      <Link to="/" className="text-sm text-slate-600 hover:text-slate-900">
        ← Track another order
      </Link>
      <h1 className="mt-2 text-2xl font-semibold">Order {orderNumber}</h1>
      <div className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500">
        Order timeline, items and the return button will appear here.
      </div>
    </section>
  )
}
