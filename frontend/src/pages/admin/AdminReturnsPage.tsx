import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { adminReturns } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { ErrorNote, Loading, StatusBadge } from '../../components/ui'
import { formatDateTime, formatRupees } from '../../lib/format'
import { select, table, tableWrap, td, th } from './adminTable'

const STATUSES = ['', 'APPROVED', 'PICKED_UP', 'RECEIVED', 'REFUND_INITIATED', 'REFUNDED', 'REJECTED', 'CANCELLED']

// AD-4: every return, newest first.
export function AdminReturnsPage() {
  const token = useAuth().adminToken!
  const [status, setStatus] = useState('')
  const returns = useQuery({ queryKey: ['admin-returns', status], queryFn: () => adminReturns(token, status), refetchInterval: 5000 })
  useSignOutOnAuthError(returns.error, 'admin')

  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-3xl font-bold">Returns</h1>
      <label>
        <span className="sr-only">Status</span>
        <select className={select} value={status} onChange={(e) => setStatus(e.target.value)}>
          {STATUSES.map((value) => (
            <option key={value} value={value}>{value ? value.replace(/_/g, ' ').toLowerCase() : 'All statuses'}</option>
          ))}
        </select>
      </label>
      {returns.isPending && <Loading what="Loading returns" />}
      <ErrorNote error={returns.error} />
      {returns.data && (
        <div className={tableWrap}>
          <table className={table}>
            <thead>
              <tr>
                <th className={th}>Return</th>
                <th className={th}>Order</th>
                <th className={th}>Requested</th>
                <th className={`${th} text-right`}>Refund</th>
                <th className={th}>Status</th>
              </tr>
            </thead>
            <tbody>
              {returns.data.map((ret) => (
                <tr key={ret.rma_number} className="hover:bg-paper">
                  <td className={td}><Link to={`/admin/returns/${ret.rma_number}`} className="font-semibold underline">{ret.rma_number}</Link></td>
                  <td className={td}><Link to={`/admin/orders/${ret.order_number}`} className="underline">{ret.order_number}</Link></td>
                  <td className={td}>{formatDateTime(ret.created_at)}</td>
                  <td className={`${td} text-right`}>{formatRupees(ret.estimated_refund_paise)}</td>
                  <td className={td}><StatusBadge status={ret.status} /></td>
                </tr>
              ))}
              {returns.data.length === 0 && <tr><td className={`${td} text-soft`} colSpan={5}>No returns yet.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
