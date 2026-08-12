import React, { useState } from 'react'
import { post } from '../api'
import { useAuth } from '../components/AuthProvider'

export default function Login() {
  const auth = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [msg, setMsg] = useState('')

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setMsg('')
    try {
      const data = await post('/api/v1/auth/login', { email, password })
      if (!data || !data.access_token || !data.refresh_token) {
        throw new Error('Invalid login response')
      }
      auth.signIn(data.access_token, data.refresh_token)
      setMsg('Login succeeded')
    } catch (err: any) {
      setMsg(err.detail || err.message || 'Login failed')
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Login</h2>
      <form onSubmit={submit}>
        <div>
          <label htmlFor="login-email">Email</label>
          <input id="login-email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label htmlFor="login-password">Password</label>
          <input id="login-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button type="submit">Login</button>
      </form>
      <p>{msg}</p>
    </div>
  )
}
