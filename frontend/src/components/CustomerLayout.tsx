import type { ReactNode } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { BackendStatus } from './BackendStatus'

function Logo() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#F2A541" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 7l9-4 9 4-9 4-9-4z" />
      <path d="M3 7v10l9 4 9-4V7" />
      <path d="M12 11v10" />
    </svg>
  )
}

const icons: Record<string, ReactNode> = {
  Orders: <><path d="M3 7l9-4 9 4-9 4-9-4z" /><path d="M3 7v10l9 4 9-4V7" /></>,
  Messages: <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />,
  Account: <><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" /></>,
}
const TABS = [
  ['/orders', 'Orders'],
  ['/messages', 'Messages'],
  ['/account', 'Account'],
] as const

function Icon({ name, size = 22 }: { name: string; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {icons[name]}
    </svg>
  )
}

// Phone: header + bottom tabs, one column. Laptop (md and up): the tabs move into the header
// and pages get room for two columns.
export function CustomerLayout() {
  const { customer } = useAuth()
  return (
    <div className="flex min-h-screen flex-col bg-paper">
      <header className="bg-ink text-paper">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-6 px-5 py-4 md:px-8">
          <Link to={customer ? '/orders' : '/login'} className="flex items-center gap-2 font-display text-lg font-bold text-paper">
            <Logo />
            Threadline
          </Link>
          {customer && (
            <nav aria-label="Main" className="hidden flex-1 items-center gap-1 md:flex">
              {TABS.map(([to, label]) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    `flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${isActive ? 'bg-ink-2 font-semibold text-paper' : 'text-mist hover:bg-ink-2'}`
                  }
                >
                  <Icon name={label} size={18} />
                  {label}
                </NavLink>
              ))}
            </nav>
          )}
          <div className="flex items-center gap-4 text-sm">
            <Link to="/track" className="hidden text-mist hover:text-paper md:inline">Track a parcel</Link>
            {customer && <span className="text-mist">Hi, {customer.name?.split(' ')[0] ?? 'there'}</span>}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-6 md:px-8 md:py-10">
        <Outlet />
      </main>

      <footer className="mx-auto w-full max-w-6xl px-5 pb-3 md:px-8 md:pb-6">
        <BackendStatus />
      </footer>

      {customer && (
        <nav aria-label="Main" className="sticky bottom-0 grid grid-cols-3 border-t border-line bg-white md:hidden">
          {TABS.map(([to, label]) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex min-h-16 flex-col items-center justify-center gap-1 text-xs ${isActive ? 'font-semibold text-ink' : 'text-soft'}`
              }
            >
              <Icon name={label} />
              {label}
            </NavLink>
          ))}
        </nav>
      )}
    </div>
  )
}
