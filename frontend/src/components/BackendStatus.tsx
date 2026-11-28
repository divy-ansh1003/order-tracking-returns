import { useQuery } from '@tanstack/react-query'
import { getPing } from '../api/client'

// Shows whether the frontend can reach the backend. Useful while setting up.
export function BackendStatus() {
  const { data, isPending, isError } = useQuery({ queryKey: ['ping'], queryFn: getPing })

  const [dot, label] = isPending
    ? ['bg-slate-400', 'Checking backend…']
    : isError
      ? ['bg-red-500', 'Backend not reachable']
      : ['bg-green-500', `Backend ${data.status}`]

  return (
    <p className="flex items-center gap-2 text-xs text-slate-500">
      <span className={`inline-block h-2 w-2 rounded-full ${dot}`} />
      {label}
    </p>
  )
}
