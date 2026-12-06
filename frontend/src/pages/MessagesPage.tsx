import { useQuery } from '@tanstack/react-query'
import { myMessages } from '../api/endpoints'
import { useAuth } from '../auth/AuthContext'
import { useSignOutOnAuthError } from '../auth/useApi'
import { ErrorNote, Loading } from '../components/ui'
import { formatDateTime } from '../lib/format'

// CU-9: every message we sent, newest first (the SMS the worker "sends").
export function MessagesPage() {
  const token = useAuth().customer!.token
  const messages = useQuery({ queryKey: ['messages'], queryFn: () => myMessages(token), refetchInterval: 4000 })
  useSignOutOnAuthError(messages.error, 'customer')

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Messages</h1>
      {messages.isPending && <Loading what="Loading messages" />}
      <ErrorNote error={messages.error} />
      {messages.data?.length === 0 && <p className="text-soft">No messages yet. We’ll text you when something changes.</p>}
      <ul className="flex flex-col gap-3">
        {messages.data?.map((message) => (
          <li key={message.id} className="rounded-2xl border border-line bg-white p-4">
            <p className="text-[15px] leading-relaxed">{message.text}</p>
            <p className="mt-1.5 text-xs text-soft">
              {message.channel} · {formatDateTime(message.created_at)}
              {message.status === 'PENDING' && ' · sending…'}
            </p>
          </li>
        ))}
      </ul>
    </div>
  )
}
