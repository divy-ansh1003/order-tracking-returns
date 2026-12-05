import { Link } from 'react-router-dom'

// CU-2: the signed-in customer's orders, newest first.
// TODO (B-06, B-11): load GET /api/v1/me/orders; send to /login without a token.
export function OrdersPage() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Your orders</h1>
      <div className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500">
        Your orders will appear here after you{' '}
        <Link to="/login" className="font-medium text-slate-900 underline">
          sign in
        </Link>
        .
      </div>
    </section>
  )
}
