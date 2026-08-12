import React, { createContext, useContext, useEffect, useCallback, useState } from 'react'
import { post } from '../api'

type AuthContextValue = {
  signedIn: boolean
  userId: string | null
  signIn: (accessToken: string, refreshToken: string) => void
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

function decodeJwt(token: string): { sub?: string } {
  try {
    const [, payload] = token.split('.')
    if (!payload) return {}
    const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
    const decoded = atob(base64)
    return JSON.parse(decodeURIComponent(Array.from(decoded).map((c) => '%' + c.charCodeAt(0).toString(16).padStart(2, '0')).join('')))
  } catch {
    return {}
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }){
  const [signedIn, setSignedIn] = useState(false)
  const [userId, setUserId] = useState<string | null>(null)

  useEffect(() => {
    const accessToken = localStorage.getItem('access_token')
    setSignedIn(Boolean(accessToken))
    if (accessToken) {
      const payload = decodeJwt(accessToken)
      setUserId(payload.sub || null)
    }
  }, [])

  const signIn = useCallback((accessToken: string, refreshToken: string) => {
    localStorage.setItem('access_token', accessToken)
    localStorage.setItem('refresh_token', refreshToken)
    const payload = decodeJwt(accessToken)
    setSignedIn(true)
    setUserId(payload.sub || null)
  }, [])

  const signOut = useCallback(async () => {
    const refreshToken = localStorage.getItem('refresh_token')
    try {
      if (refreshToken) {
        await post('/api/v1/auth/logout', { refresh_token: refreshToken })
      }
    } catch {
      // ignore failures on logout
    }
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    setSignedIn(false)
    setUserId(null)
  }, [])

  return (
    <AuthContext.Provider value={{ signedIn, userId, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(){
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}
