import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api, setCsrfToken } from '../lib/api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    api.get('/auth/me', { signal: controller.signal }).then(({ data }) => {
      setUser(data.data.user)
      setCsrfToken(data.data.csrf_token)
    }).catch((error) => {
      if (error.name !== 'CanceledError' && error.name !== 'AbortError') setUser(null)
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [])

  const value = useMemo(() => ({
    user,
    loading,
    login: async (email, password) => {
      const { data } = await api.post('/auth/login', { email, password })
      setUser(data.data.user)
      setCsrfToken(data.data.csrf_token)
      return data.data.user
    },
    logout: async () => {
      try { await api.post('/auth/logout') } finally { setUser(null); setCsrfToken('') }
    },
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider.')
  return context
}
