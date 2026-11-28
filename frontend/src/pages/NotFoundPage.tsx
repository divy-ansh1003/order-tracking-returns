import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <section className="text-center">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <Link to="/" className="mt-4 inline-block text-sm text-slate-600 underline">
        Go to order tracking
      </Link>
    </section>
  )
}
