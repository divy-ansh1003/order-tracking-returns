import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { adminLogin } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { btnPrimary, ErrorNote, input } from '../../components/ui'

// AD-1: staff sign in with email + password (the password comes from backend/.env or the seed output).
export function AdminLoginPage() {
  const navigate = useNavigate()
  const { signInAdmin } = useAuth()
  const [email, setEmail] = useState('admin@demo.store')
  const [password, setPassword] = useState('')
  const login = useMutation({
    mutationFn: () => adminLogin(email, password),
    onSuccess: (result) => {
      signInAdmin(result.access_token)
      navigate('/admin/orders', { replace: true })
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    login.mutate()
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-ink p-5">
      <form onSubmit={submit} className="flex w-full max-w-sm flex-col gap-4 rounded-2xl bg-paper p-6">
        <h1 className="font-display text-2xl font-bold">
          Threadline <span className="text-[#9A5B00]">ops</span>
        </h1>
        <label className="flex flex-col gap-1.5">
          <span className="text-sm font-semibold">Email</span>
          <input className={input} type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1.5">
          <span className="text-sm font-semibold">Password</span>
          <input className={input} type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <ErrorNote error={login.error} />
        <button type="submit" className={btnPrimary} disabled={login.isPending}>
          {login.isPending ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </div>
  )
}
