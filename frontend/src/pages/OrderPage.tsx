import { Link, useParams } from 'react-router-dom'

// CU-3, CU-4, CU-8: order detail with each shipment's tracking timeline, returns and cancel.
// TODO (B-06, B-11): load GET /api/v1/me/orders/{orderNumber} with the customer token.
export function OrderPage() {
  const { orderNumber } = useParams()

  return (
    <section>
      <Link to="/orders" className="text-sm text-slate-600 hover:text-slate-900">
        ← Your orders
      </Link>
      <h1 className="mt-2 text-2xl font-semibold">Order {orderNumber}</h1>
      <div className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500">
        Shipments with their tracking timelines, returns and the cancel button will appear here.
      </div>
    </section>
  )
}
