import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { requestOtp, verifyOtp, type OtpSent } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { btnPrimary, Card, ErrorNote, input } from '../components/ui'

// CU-1: phone + one-time code. In demo mode the backend returns the code and we show it.
export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const { signInCustomer } = useAuth()
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [sent, setSent] = useState<OtpSent | null>(null)

  const send = useMutation({ mutationFn: () => requestOtp(phone), onSuccess: setSent })
  const verify = useMutation({
    mutationFn: () => verifyOtp(phone, code),
    onSuccess: (result) => {
      queryClient.clear()
      signInCustomer({
        token: result.access_token,
        name: result.customer.name,
        phoneMasked: result.customer.phone_masked,
      })
      const from = (location.state as { from?: string } | null)?.from
      navigate(from ?? '/orders', { replace: true })
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (sent) verify.mutate()
    else send.mutate()
  }

  return (
    <div className="mx-auto flex w-full max-w-md flex-col gap-6 md:pt-6">
      <div>
        <h1 className="font-display text-3xl font-bold leading-tight">Sign in to track your orders</h1>
        <p className="mt-2 text-[15px] text-soft">We’ll text a 6-digit code to your phone. No password needed.</p>
      </div>

      <Card>
        <form onSubmit={submit} className="flex flex-col gap-4">
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-semibold">Phone number</span>
            <input
              className={`${input} disabled:bg-paper-2 disabled:text-soft`}
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              required
              placeholder="98765 43210"
              value={phone}
              disabled={sent !== null}
              onChange={(e) => setPhone(e.target.value)}
            />
          </label>

          {sent?.demo_code && (
            <div className="flex items-center justify-between gap-3 rounded-xl bg-[#FBE3BE] px-3.5 py-3 text-sm text-[#5C3A05]">
              <span>
                <b>Demo mode:</b> your code is <b className="tracking-widest">{sent.demo_code}</b>
              </span>
              <button type="button" className="font-semibold underline" onClick={() => setCode(sent.demo_code ?? '')}>
                Fill in
              </button>
            </div>
          )}

          {sent && (
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-semibold">One-time code</span>
              <input
                className={`${input} text-xl tracking-[0.4em]`}
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                required
                autoFocus
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
              />
              <span className="text-sm text-soft">
                Code sent to {sent.phone_masked} · valid for {Math.round(sent.expires_in / 60)} minutes
              </span>
            </label>
          )}

          <ErrorNote error={send.error ?? verify.error} />

          <button type="submit" className={btnPrimary} disabled={send.isPending || verify.isPending}>
            {sent ? (verify.isPending ? 'Checking…' : 'Verify and sign in') : send.isPending ? 'Sending…' : 'Send code'}
          </button>
          {sent && (
            <button
              type="button"
              className="min-h-11 text-sm underline"
              onClick={() => {
                setSent(null)
                setCode('')
                verify.reset()
              }}
            >
              Change number
            </button>
          )}
        </form>
      </Card>

      <p className="text-center text-sm text-soft">
        Have a tracking number? <Link to="/track" className="font-semibold text-ink underline">Track a parcel without signing in</Link>
      </p>
    </div>
  )
}
