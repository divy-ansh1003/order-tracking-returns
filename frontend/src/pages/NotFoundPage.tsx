import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <section className="py-12 text-center">
      <h1 className="font-display text-2xl font-bold">Page not found</h1>
      <Link to="/" className="mt-4 inline-block text-sm text-soft underline">Go to your orders</Link>
    </section>
  )
}
