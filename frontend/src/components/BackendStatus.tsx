import { useQuery } from '@tanstack/react-query'
import { getPing } from '../api/client'

// A small dot at the bottom: green when the frontend can reach the backend.
export function BackendStatus({ className = 'text-soft' }: { className?: string }) {
  const { data, isPending, isError } = useQuery({
    queryKey: ['ping'],
    queryFn: getPing,
    refetchInterval: 15_000,
  })

  const [dot, label] = isPending
    ? ['bg-soft', 'Checking backend…']
    : isError
      ? ['bg-[#C2410C]', 'Backend not reachable']
      : ['bg-[#1E5631]', `Backend ${data.status}`]

  return (
    <p className={`flex items-center gap-2 text-xs ${className}`}>
      <span className={`inline-block h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </p>
  )
}
