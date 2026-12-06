import { useQueryClient } from '@tanstack/react-query'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { BackendStatus } from './BackendStatus'

const link = ({ isActive }: { isActive: boolean }) =>
  `block rounded-lg px-3 py-2.5 text-sm ${isActive ? 'bg-ink-2 font-semibold text-paper' : 'text-mist hover:bg-ink-2'}`

// The operations panel: a dark sidebar and a wide work area.
export function AdminLayout() {
  const { signOutAdmin } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  return (
    <div className="flex min-h-screen flex-col bg-paper md:flex-row">
      <aside className="flex flex-col gap-1 bg-ink p-4 text-paper md:w-56 md:shrink-0">
        <p className="mb-4 font-display text-lg font-bold">
          Threadline <span className="text-sm font-normal text-accent">ops</span>
        </p>
        <nav aria-label="Admin" className="flex flex-wrap gap-1 md:flex-col">
          <NavLink to="/admin/orders" className={link}>Orders</NavLink>
          <NavLink to="/admin/returns" className={link}>Returns</NavLink>
          <NavLink to="/admin/refunds" className={link}>Failed refunds</NavLink>
          <NavLink to="/admin/messages" className={link}>Message log</NavLink>
        </nav>
        <div className="mt-auto flex flex-col gap-3 pt-6">
          <BackendStatus className="text-mist" />
          <button
            type="button"
            className="rounded-lg border border-ink-2 px-3 py-2 text-left text-sm text-mist hover:bg-ink-2"
            onClick={() => {
              signOutAdmin()
              queryClient.clear()
              navigate('/admin/login')
            }}
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-5 md:p-8">
        <Outlet />
      </main>
    </div>
  )
}
