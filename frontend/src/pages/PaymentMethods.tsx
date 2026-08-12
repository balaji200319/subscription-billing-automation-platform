import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function PaymentMethods(){
  const [methods, setMethods] = useState<any[]>([])
  const [token, setToken] = useState('')

  async function load(){
    try{ const d = await get('/api/v1/payment-methods'); setMethods(d || []) }catch(e){ setMethods([]) }
  }

  useEffect(()=>{ load() }, [])

  async function save(){
    try{ await post('/api/v1/payment-methods', { token }); setToken(''); load(); alert('Saved') }catch(e){ alert('Save failed') }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Payment Methods</h2>
      <div>
        <input placeholder="payment token" value={token} onChange={e=>setToken(e.target.value)} />
        <button onClick={save}>Save</button>
      </div>
      <ul>
        {methods.map(m=> <li key={m.id}>{m.provider} • {m.card_brand} ****{m.last4} {m.is_default ? '(default)' : ''}</li>)}
      </ul>
    </div>
  )
}
