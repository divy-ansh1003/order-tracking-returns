import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'

// CU-1: sign in with phone + one-time code.
// TODO (B-05, B-11): call POST /api/v1/auth/otp/request, then /auth/otp/verify,
// keep the customer token, and go to /orders. In demo mode the API returns the code.
export function LoginPage() {
  const navigate = useNavigate()
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!codeSent) {
      setCodeSent(true)
      return
    }
    navigate('/orders')
  }

  return (
    <section className="mx-auto max-w-md">
      <h1 className="text-2xl font-semibold">Sign in</h1>
      <p className="mt-1 text-sm text-slate-600">
        {codeSent ? `Enter the 6-digit code sent to ${phone}.` : 'We will text a one-time code to your phone.'}
      </p>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4 rounded-lg border border-slate-200 bg-white p-5">
        <label className="block">
          <span className="text-sm font-medium">Phone number</span>
          <input
            required
            type="tel"
            value={phone}
            disabled={codeSent}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="98765 43210"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 disabled:bg-slate-100"
          />
        </label>
        {codeSent && (
          <label className="block">
            <span className="text-sm font-medium">One-time code</span>
            <input
              required
              inputMode="numeric"
              maxLength={6}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="123456"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 tracking-widest"
            />
          </label>
        )}
        <button type="submit" className="w-full rounded-md bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-700">
          {codeSent ? 'Verify and sign in' : 'Send code'}
        </button>
      </form>
    </section>
  )
}
