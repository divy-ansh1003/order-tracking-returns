import type { ReactNode } from 'react'
import { ApiError } from '../api/client'
import { humanize } from '../lib/format'

// Shared look: buttons, cards, badges, loading and error states.

export const btnPrimary =
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-ink px-4 font-semibold text-paper hover:bg-ink-2 disabled:cursor-not-allowed disabled:bg-paper-2 disabled:text-soft'
export const btnAccent =
  'inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-accent px-4 font-bold text-ink hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-60'
export const btnQuiet =
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border border-line bg-white px-4 font-medium text-ink hover:bg-paper-2 disabled:cursor-not-allowed disabled:text-soft'
export const input =
  'h-12 w-full rounded-xl border border-line bg-white px-3.5 text-base text-ink placeholder:text-soft/70 focus:border-ink'

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-line bg-white p-4 ${className}`}>{children}</section>
}

// Colour + words: every badge says its status in text, never colour alone.
const TONES: Record<string, string> = {
  good: 'bg-[#D8EBDD] text-[#1E5631]',
  warn: 'bg-[#FBE3BE] text-[#5C3A05]',
  bad: 'bg-[#FDE2D3] text-[#7C2D12]',
  info: 'bg-[#E3E8F2] text-ink',
  quiet: 'bg-paper-2 text-soft',
}
const STATUS_TONE: Record<string, keyof typeof TONES> = {
  DELIVERED: 'good',
  REFUNDED: 'good',
  SUCCESS: 'good',
  COMPLETED: 'good',
  SENT: 'good',
  PARTIALLY_DELIVERED: 'warn',
  PARTIALLY_SHIPPED: 'warn',
  OUT_FOR_DELIVERY: 'warn',
  REFUND_INITIATED: 'warn',
  INITIATED: 'warn',
  PENDING: 'warn',
  DELIVERY_FAILED: 'bad',
  RTO_IN_TRANSIT: 'bad',
  RTO_DELIVERED: 'bad',
  REJECTED: 'bad',
  FAILED: 'bad',
  CANCELLED: 'quiet',
}

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const tone = TONES[STATUS_TONE[status] ?? 'info']
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}>
      {label ?? humanize(status)}
    </span>
  )
}

export function Loading({ what = 'Loading' }: { what?: string }) {
  return (
    <p role="status" className="flex items-center gap-2 py-8 text-sm text-soft">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-ink" aria-hidden="true" />
      {what}…
    </p>
  )
}

/** Shows the backend's own message, e.g. "Return window closed on 2 Dec". */
export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null
  const message = error instanceof ApiError ? error.message : 'Something went wrong. Try again.'
  return (
    <p role="alert" className="rounded-xl bg-[#FDE2D3] px-3.5 py-3 text-sm text-[#7C2D12]">
      {message}
    </p>
  )
}

export function Row({ label, value, strong = false }: { label: ReactNode; value: ReactNode; strong?: boolean }) {
  return (
    <div className={`flex items-start justify-between gap-4 ${strong ? 'border-t border-line pt-2.5 font-semibold' : ''}`}>
      <span className={strong ? '' : 'text-soft'}>{label}</span>
      <span className="text-right">{value}</span>
    </div>
  )
}
