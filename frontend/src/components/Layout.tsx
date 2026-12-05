import { Link, Outlet } from 'react-router-dom'
import { BackendStatus } from './BackendStatus'

export function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <Link to="/" className="font-semibold">
            Order Tracking &amp; Returns
          </Link>
          <nav className="flex items-center gap-4 text-sm">
            <Link to="/orders" className="text-slate-600 hover:text-slate-900">
              Your orders
            </Link>
            <Link to="/track" className="text-slate-600 hover:text-slate-900">
              Track a parcel
            </Link>
            <Link to="/admin/login" className="text-slate-600 hover:text-slate-900">
              Admin
            </Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-3xl px-4 py-3">
          <BackendStatus />
        </div>
      </footer>
    </div>
  )
}
