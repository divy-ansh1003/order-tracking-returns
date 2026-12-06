// Money is whole paise everywhere in the API: 101200 paise = ₹1,012.

const rupees = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 0,
})

export function formatRupees(paise: number): string {
  return rupees.format(Math.round(paise) / 100)
}

const dateTime = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  hour: 'numeric',
  minute: '2-digit',
})
const dateOnly = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short' })

export function formatDateTime(iso: string): string {
  return dateTime.format(new Date(iso))
}

/** '2026-12-10' (a date without time) or a full timestamp → '10 Dec' */
export function formatDate(iso: string): string {
  const value = iso.length === 10 ? new Date(`${iso}T12:00:00`) : new Date(iso)
  return dateOnly.format(value)
}

/** 'OUT_FOR_DELIVERY' → 'Out for delivery' */
export function humanize(code: string): string {
  const words = code.toLowerCase().replaceAll('_', ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

export function paymentLabel(method: string): string {
  return { CARD: 'Card', UPI: 'UPI', COD: 'Cash on delivery' }[method] ?? method
}
