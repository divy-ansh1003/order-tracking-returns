import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { adminRefunds, retryRefund } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { btnPrimary, ErrorNote, Loading, StatusBadge } from '../../components/ui'
import { formatDateTime, formatRupees } from '../../lib/format'
import { select, table, tableWrap, td, th } from './adminTable'

// AD-5: refunds the gateway turned down. Retry reuses the same idempotency key, so it can't pay twice.
export function AdminRefundsPage() {
  const token = useAuth().adminToken!
  const queryClient = useQueryClient()
  const [status, setStatus] = useState('FAILED')
  const refunds = useQuery({ queryKey: ['admin-refunds', status], queryFn: () => adminRefunds(token, status), refetchInterval: 5000 })
  useSignOutOnAuthError(refunds.error, 'admin')
  const retry = useMutation({
    mutationFn: (id: number) => retryRefund(token, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-refunds'] }),
  })

  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-3xl font-bold">Refunds</h1>
      <label>
        <span className="sr-only">Status</span>
        <select className={select} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="FAILED">Failed</option>
          <option value="INITIATED">In progress</option>
          <option value="SUCCESS">Paid</option>
          <option value="">All</option>
        </select>
      </label>
      {refunds.isPending && <Loading what="Loading refunds" />}
      <ErrorNote error={refunds.error ?? retry.error} />
      {refunds.data && (
        <div className={tableWrap}>
          <table className={table}>
            <thead>
              <tr>
                <th className={th}>Refund</th>
                <th className={th}>Method</th>
                <th className={`${th} text-right`}>Amount</th>
                <th className={th}>Attempts</th>
                <th className={th}>Updated</th>
                <th className={th}>Status</th>
                <th className={th}></th>
              </tr>
            </thead>
            <tbody>
              {refunds.data.map((refund) => (
                <tr key={refund.id}>
                  <td className={td}>#{refund.id}{refund.gateway_ref && <span className="block font-mono text-xs text-soft">{refund.gateway_ref}</span>}</td>
                  <td className={td}>{refund.method === 'STORE_CREDIT' ? 'Store credit' : 'Original payment'}</td>
                  <td className={`${td} text-right`}>{formatRupees(refund.amount_paise)}</td>
                  <td className={td}>{refund.attempts}</td>
                  <td className={td}>{formatDateTime(refund.updated_at)}</td>
                  <td className={td}><StatusBadge status={refund.status} /></td>
                  <td className={td}>
                    {refund.status === 'FAILED' && (
                      <button type="button" className={btnPrimary} disabled={retry.isPending} onClick={() => retry.mutate(refund.id)}>
                        Retry
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {refunds.data.length === 0 && (
                <tr><td className={`${td} text-soft`} colSpan={7}>{status === 'FAILED' ? 'No failed refunds. 🎉' : 'Nothing here.'}</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
