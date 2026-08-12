import React, { useEffect, useState } from 'react'
import { get } from '../api'

export default function AdminSubscriptions(){
  const [items, setItems] = useState<any[]>([])

  async function load(){
    try{ const d = await get('/api/v1/subscriptions'); setItems(d.items || d || []) }catch(e){ setItems([]) }
  }

  useEffect(()=>{ load() }, [])

  return (
    <div id="admin-subscriptions" style={{ padding: 24 }}>
      <h3>Admin — Subscriptions</h3>
      <table style={{ width: '100%' }}>
        <thead><tr><th>ID</th><th>Customer</th><th>Plan</th><th>Status</th><th>Start</th></tr></thead>
        <tbody>
          {items.map(s=> <tr key={s.id}><td>{s.id}</td><td>{s.customer_id}</td><td>{s.plan_id}</td><td>{s.status}</td><td>{s.start_date}</td></tr>)}
        </tbody>
      </table>
    </div>
  )
}
