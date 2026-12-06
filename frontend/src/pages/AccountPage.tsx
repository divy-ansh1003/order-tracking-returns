import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { myStoreCredit } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { btnQuiet, Card, ErrorNote, Loading } from '../components/ui'
import { formatDate, formatRupees } from '../lib/format'

export function AccountPage() {
  const { customer, signOutCustomer } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const credit = useQuery({ queryKey: ['store-credit'], queryFn: () => myStoreCredit(customer!.token) })
  useSignOutOnAuthError(credit.error, 'customer')

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Account</h1>
      <Card>
        <p className="font-semibold">{customer?.name ?? 'Customer'}</p>
        <p className="text-sm text-soft">{customer?.phoneMasked}</p>
      </Card>
      <Card className="flex flex-col gap-2">
        <h2 className="font-semibold">Store credit</h2>
        {credit.isPending && <Loading />}
        <ErrorNote error={credit.error} />
        {credit.data && (
          <>
            <p className="font-display text-3xl font-bold">{formatRupees(credit.data.balance_paise)}</p>
            {credit.data.entries.map((entry) => (
              <p key={`${entry.reason}-${entry.created_at}`} className="flex justify-between text-sm">
                <span className="text-soft">{entry.reason} · {formatDate(entry.created_at)}</span>
                <span>{formatRupees(entry.amount_paise)}</span>
              </p>
            ))}
          </>
        )}
      </Card>
      <button
        type="button"
        className={`${btnQuiet} md:self-start`}
        onClick={() => {
          signOutCustomer()
          queryClient.clear()
          navigate('/login')
        }}
      >
        Sign out
      </button>
    </div>
  )
}
