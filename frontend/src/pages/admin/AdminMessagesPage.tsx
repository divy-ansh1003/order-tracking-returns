import { useQuery } from '@tanstack/react-query'
import { messageLog } from '../../api/endpoints'
import { useAuth } from '../../auth/AuthContext'
import { useSignOutOnAuthError } from '../../auth/useApi'
import { ErrorNote, Loading, StatusBadge } from '../../components/ui'
import { formatDateTime, humanize } from '../../lib/format'
import { table, tableWrap, td, th } from './adminTable'

// AD-8: everything the outbox holds. PENDING means the worker hasn't sent it yet.
export function AdminMessagesPage() {
  const token = useAuth().adminToken!
  const log = useQuery({ queryKey: ['admin-messages'], queryFn: () => messageLog(token), refetchInterval: 4000 })
  useSignOutOnAuthError(log.error, 'admin')

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="font-display text-3xl font-bold">Message log</h1>
        <p className="text-sm text-soft">Messages stay Pending until the worker is running.</p>
      </div>
      {log.isPending && <Loading what="Loading messages" />}
      <ErrorNote error={log.error} />
      {log.data && (
        <div className={tableWrap}>
          <table className={table}>
            <thead>
              <tr>
                <th className={th}>When</th>
                <th className={th}>Customer</th>
                <th className={th}>Template</th>
                <th className={th}>Text</th>
                <th className={th}>Tries</th>
                <th className={th}>Status</th>
              </tr>
            </thead>
            <tbody>
              {log.data.map((message) => (
                <tr key={message.id}>
                  <td className={`${td} whitespace-nowrap`}>{formatDateTime(message.created_at)}</td>
                  <td className={td}>#{message.customer_id}</td>
                  <td className={td}>{humanize(message.template)}</td>
                  <td className={`${td} max-w-md`}>{message.text}</td>
                  <td className={td}>{message.attempts}</td>
                  <td className={td}><StatusBadge status={message.status} /></td>
                </tr>
              ))}
              {log.data.length === 0 && <tr><td className={`${td} text-soft`} colSpan={6}>No messages yet.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
