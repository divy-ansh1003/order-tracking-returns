import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { createReturn, quoteReturn, returnOptions } from '../api/endpoints'
import type { RefundMethod, ReturnLine, ReturnReason } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { btnAccent, btnPrimary, btnQuiet, Card, ErrorNote, Loading, Row } from '../components/ui'
import { formatDate, formatRupees } from '../lib/format'

type Step = 1 | 2 | 3
const STEPS = ['Items', 'Reason', 'Review']

// CU-5, CU-7: pick items → reason → where the money goes, with the exact refund → confirm.
export function ReturnFlowPage() {
  const { orderNumber = '' } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const token = useAuth().customer!.token
  const [step, setStep] = useState<Step>(1)
  const [quantities, setQuantities] = useState<Record<number, number>>({})
  const [reason, setReason] = useState<ReturnReason | null>(null)
  const [method, setMethod] = useState<RefundMethod | null>(null)
  // One key for this whole attempt: a double click or a retry can't create two returns.
  const [idempotencyKey] = useState(() => crypto.randomUUID())

  const options = useQuery({
    queryKey: ['return-options', orderNumber],
    queryFn: () => returnOptions(token, orderNumber),
  })
  useSignOutOnAuthError(options.error, 'customer')

  const lines: ReturnLine[] = useMemo(
    () =>
      Object.entries(quantities)
        .filter(([, quantity]) => quantity > 0)
        .map(([id, quantity]) => ({ order_item_id: Number(id), quantity })),
    [quantities],
  )

  const quote = useQuery({
    queryKey: ['quote', orderNumber, reason, lines],
    queryFn: () => quoteReturn(token, orderNumber, reason!, lines),
    enabled: step === 3 && reason !== null && lines.length > 0,
  })

  const submit = useMutation({
    mutationFn: (refundMethod: RefundMethod) =>
      createReturn(token, orderNumber, { reason: reason!, refund_method: refundMethod, items: lines }, idempotencyKey),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ['order', orderNumber] })
      queryClient.invalidateQueries({ queryKey: ['return-options', orderNumber] })
      navigate(`/returns/${created.rma_number}`, { replace: true })
    },
  })

  if (options.isPending) return <Loading what="Checking what can be returned" />
  if (options.isError) return <ErrorNote error={options.error} />
  const data = options.data
  const methods = data.refund_methods
  const chosenMethod = method ?? methods[0]
  const names = new Map(data.items.map((item) => [item.order_item_id, item]))

  return (
    <div className={`mx-auto flex w-full flex-col gap-4 ${step === 3 ? 'max-w-5xl' : 'max-w-2xl'}`}>
      <div>
        <Link to={`/orders/${orderNumber}`} className="text-sm text-soft hover:text-ink">
          ← Order {orderNumber}
        </Link>
        <h1 className="mt-1 font-display text-2xl font-bold">Return items</h1>
      </div>

      <ol aria-label="Steps" className="grid grid-cols-3 gap-2 text-xs font-semibold">
        {STEPS.map((label, index) => {
          const number = index + 1
          const state = number < step ? 'done' : number === step ? 'current' : 'next'
          return (
            <li
              key={label}
              aria-current={state === 'current' ? 'step' : undefined}
              className={`rounded-lg px-2 py-2 text-center ${state === 'current' ? 'bg-ink text-paper' : state === 'done' ? 'bg-[#E3E8F2]' : 'bg-paper-2 text-soft'}`}
            >
              {number} · {label}
              {state === 'done' && ' ✓'}
            </li>
          )
        })}
      </ol>

      {step === 1 && (
        <Card className="flex flex-col gap-3">
          <h2 className="font-semibold">Which items are you returning?</h2>
          {data.items.map((item) => {
            const available = item.returnable_quantity
            const chosen = quantities[item.order_item_id] ?? 0
            return (
              <div
                key={item.order_item_id}
                className={`flex items-center justify-between gap-3 rounded-xl border p-3 ${chosen > 0 ? 'border-2 border-ink' : 'border-line'}`}
              >
                <div>
                  <p className="font-medium">{item.product_name}</p>
                  <p className="text-sm text-soft">
                    {item.variant} · {formatRupees(item.unit_price_paise)}
                  </p>
                  <p className="text-xs text-soft">
                    {available > 0
                      ? `${available} can be returned${item.return_by ? ` until ${formatDate(item.return_by)}` : ''}`
                      : item.reason_unavailable}
                  </p>
                </div>
                {available > 0 && (
                  <label className="flex items-center gap-2 text-sm">
                    <span className="sr-only">Quantity of {item.product_name}</span>
                    <select
                      className="h-11 rounded-lg border border-line bg-white px-2"
                      value={chosen}
                      onChange={(e) => setQuantities({ ...quantities, [item.order_item_id]: Number(e.target.value) })}
                    >
                      {Array.from({ length: available + 1 }, (_, n) => (
                        <option key={n} value={n}>
                          {n}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
              </div>
            )
          })}
          <button type="button" className={btnPrimary} disabled={lines.length === 0} onClick={() => setStep(2)}>
            Continue
          </button>
        </Card>
      )}

      {step === 2 && (
        <Card>
          <fieldset className="flex flex-col gap-2.5">
            <legend className="mb-2 font-semibold">Why are you returning it?</legend>
            {data.reasons.map((option) => (
              <label
                key={option.code}
                className={`flex min-h-12 items-center gap-3 rounded-xl border px-3.5 ${reason === option.code ? 'border-2 border-ink' : 'border-line'}`}
              >
                <input
                  type="radio"
                  name="reason"
                  className="h-4.5 w-4.5 accent-ink"
                  checked={reason === option.code}
                  onChange={() => setReason(option.code)}
                />
                <span className="text-sm">
                  {option.label}
                  {option.seller_fault && <span className="text-soft"> · no return fee</span>}
                </span>
              </label>
            ))}
          </fieldset>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <button type="button" className={btnQuiet} onClick={() => setStep(1)}>
              Back
            </button>
            <button type="button" className={btnPrimary} disabled={!reason} onClick={() => setStep(3)}>
              Continue
            </button>
          </div>
        </Card>
      )}

      {step === 3 && (
        <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_400px] lg:gap-6">
          <div className="flex flex-col gap-4">
            <Card className="flex flex-col gap-1">
              <h2 className="font-semibold">Returning</h2>
              {lines.map((line) => (
                <p key={line.order_item_id} className="text-sm text-soft">
                  {line.quantity} × {names.get(line.order_item_id)?.product_name} ·{' '}
                  {names.get(line.order_item_id)?.variant}
                </p>
              ))}
              <p className="text-sm text-soft">Reason: {data.reasons.find((r) => r.code === reason)?.label}</p>
            </Card>

            <Card>
              <fieldset className="flex flex-col gap-2.5">
                <legend className="mb-2 font-semibold">Where should the money go?</legend>
                {methods.map((value) => (
                  <label
                    key={value}
                    className={`flex min-h-12 items-center gap-3 rounded-xl border px-3.5 ${chosenMethod === value ? 'border-2 border-ink' : 'border-line'}`}
                  >
                    <input
                      type="radio"
                      name="method"
                      className="accent-ink"
                      checked={chosenMethod === value}
                      onChange={() => setMethod(value)}
                    />
                    <span className="text-sm">
                      {value === 'ORIGINAL' ? (
                        <>
                          <b>Original payment</b> · back to your card or UPI
                        </>
                      ) : (
                        <>
                          <b>Store credit</b> · instant, for your next order
                        </>
                      )}
                    </span>
                  </label>
                ))}
                {methods.length === 1 && (
                  <p className="text-xs text-soft">Cash on delivery orders are refunded as store credit.</p>
                )}
              </fieldset>
            </Card>
          </div>
          <div className="flex flex-col gap-4 lg:sticky lg:top-6">
            <Card className="flex flex-col gap-2.5 text-sm">
              <h2 className="font-semibold">Your refund</h2>
              {quote.isPending && <Loading what="Working out your refund" />}
              <ErrorNote error={quote.error} />
              {quote.data && (
                <>
                  <Row label="Item price" value={formatRupees(sum(quote.data.lines, 'item_amount_paise'))} />
                  <Row label="Coupon share" value={`−${formatRupees(sum(quote.data.lines, 'discount_share_paise'))}`} />
                  <Row
                    label="Tax paid on it (18%)"
                    value={`+${formatRupees(sum(quote.data.lines, 'tax_share_paise'))}`}
                  />
                  <Row
                    label={
                      <>
                        Shipping share
                        <br />
                        <span className="text-xs">refunded for damaged or wrong items</span>
                      </>
                    }
                    value={formatRupees(sum(quote.data.lines, 'shipping_share_paise'))}
                  />
                  <Row
                    label={
                      <>
                        Return fee
                        <br />
                        <span className="text-xs">size and change-of-mind returns</span>
                      </>
                    }
                    value={
                      quote.data.return_fee_paise ? `−${formatRupees(quote.data.return_fee_paise)}` : formatRupees(0)
                    }
                  />
                  <div className="flex items-baseline justify-between border-t border-line pt-2.5">
                    <span className="font-semibold">You get back</span>
                    <span className="font-display text-2xl font-bold">{formatRupees(quote.data.total_paise)}</span>
                  </div>
                </>
              )}
            </Card>

            <p className="rounded-xl bg-[#E3E8F2] px-3.5 py-3 text-sm">
              A courier picks it up from your address. The refund starts as soon as it reaches our warehouse, and we’ll
              text you at each step.
            </p>
            <ErrorNote error={submit.error} />
            <div className="grid grid-cols-[1fr_2fr] gap-3">
              <button type="button" className={btnQuiet} onClick={() => setStep(2)}>
                Back
              </button>
              <button
                type="button"
                className={btnAccent}
                disabled={!quote.data || submit.isPending}
                onClick={() => submit.mutate(chosenMethod)}
              >
                {submit.isPending
                  ? 'Confirming…'
                  : `Confirm return${quote.data ? ` · ${formatRupees(quote.data.total_paise)}` : ''}`}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function sum<T extends Record<string, number>>(lines: T[], key: keyof T): number {
  return lines.reduce((total, line) => total + line[key], 0)
}
