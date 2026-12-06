import { useEffect } from 'react'
import { ApiError } from '../api/client'
import { useAuth } from './AuthContext'

/** An expired or rejected token signs the user out, which sends them to the login page. */
export function useSignOutOnAuthError(error: unknown, who: 'customer' | 'admin') {
  const { signOutCustomer, signOutAdmin } = useAuth()
  useEffect(() => {
    if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
      if (who === 'customer') signOutCustomer()
      else signOutAdmin()
    }
  }, [error, who, signOutCustomer, signOutAdmin])
}
