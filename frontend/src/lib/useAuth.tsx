import React, { createContext, useContext, useEffect, useState } from 'react'
import { getMe, login as loginApi, register as registerApi } from './api'

export type AuthContextState = {
  token: string | null
  user: any | null
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, name?: string) => Promise<void>
  logout: () => void
  ready: boolean
}

const AuthContext = createContext<AuthContextState | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'))
  const [user, setUser] = useState<any | null>(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    async function loadUser() {
      if (!token) {
        setReady(true)
        return
      }
      try {
        const me = await getMe(token)
        setUser(me)
      } catch (e) {
        console.warn('Failed to load user', e)
        setToken(null)
        localStorage.removeItem('token')
      } finally {
        setReady(true)
      }
    }
    loadUser()
  }, [token])

  async function login(email: string, password: string) {
    const res = await loginApi(email, password)
    setToken(res.access_token)
    localStorage.setItem('token', res.access_token)
    const me = await getMe(res.access_token)
    setUser(me)
  }

  async function register(email: string, password: string, name?: string) {
    await registerApi({ email, password, name })
    await login(email, password)
  }

  function logout() {
    setToken(null)
    setUser(null)
    localStorage.removeItem('token')
  }

  return (
    <AuthContext.Provider value={{ token, user, login, register, logout, ready }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
