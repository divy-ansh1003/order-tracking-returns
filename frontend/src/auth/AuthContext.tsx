import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'

// Customer token: localStorage, so Priya stays signed in across tabs and reloads (24 h).
// Admin token: sessionStorage, so it is forgotten when the admin closes the tab (8 h max).
const CUSTOMER_KEY = 'tl.customer'
const ADMIN_KEY = 'tl.admin'

type Customer = { token: string; name: string | null; phoneMasked: string }

type AuthState = {
  customer: Customer | null
  adminToken: string | null
  signInCustomer: (customer: Customer) => void
  signOutCustomer: () => void
  signInAdmin: (token: string) => void
  signOutAdmin: () => void
}

const AuthContext = createContext<AuthState | null>(null)

function read<T>(storage: Storage, key: string): T | null {
  try {
    const raw = storage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : null
  } catch {
    return null
  }
}

function write(storage: Storage, key: string, value: unknown) {
  try {
    if (value === null) storage.removeItem(key)
    else storage.setItem(key, JSON.stringify(value))
  } catch {
    // Storage can be unavailable (private mode); the session then lasts until reload.
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [customer, setCustomer] = useState<Customer | null>(() => read(localStorage, CUSTOMER_KEY))
  const [adminToken, setAdminToken] = useState<string | null>(() => read(sessionStorage, ADMIN_KEY))

  const signInCustomer = useCallback((value: Customer) => {
    write(localStorage, CUSTOMER_KEY, value)
    setCustomer(value)
  }, [])
  const signOutCustomer = useCallback(() => {
    write(localStorage, CUSTOMER_KEY, null)
    setCustomer(null)
  }, [])
  const signInAdmin = useCallback((token: string) => {
    write(sessionStorage, ADMIN_KEY, token)
    setAdminToken(token)
  }, [])
  const signOutAdmin = useCallback(() => {
    write(sessionStorage, ADMIN_KEY, null)
    setAdminToken(null)
  }, [])

  const value = useMemo(
    () => ({ customer, adminToken, signInCustomer, signOutCustomer, signInAdmin, signOutAdmin }),
    [customer, adminToken, signInCustomer, signOutCustomer, signInAdmin, signOutAdmin],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// oxlint-disable-next-line react/only-export-components
export function useAuth(): AuthState {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}
