import { createContext, useContext, useEffect, useState } from 'react'
import { api } from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!localStorage.getItem('hm_token'))

  useEffect(() => {
    if (!localStorage.getItem('hm_token')) return
    api.get('/auth/me')
      .then((r) => setUser(r.data))
      .catch(() => localStorage.removeItem('hm_token'))
      .finally(() => setLoading(false))
  }, [])

  const authenticate = async (mode, body) => {
    const { data } = await api.post(`/auth/${mode}`, body)
    localStorage.setItem('hm_token', data.token)
    setUser(data.user)
  }

  const logout = () => {
    localStorage.removeItem('hm_token')
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, loading, authenticate, logout }}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
