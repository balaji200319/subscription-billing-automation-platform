import React, { useEffect, useState } from 'react'
import { get } from '../api'

export default function AdminRefunds(){
  const [items, setItems] = useState<any[]>([])
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/refunds'); setItems(d.items || d || []) }catch(e){ setItems([]) } })() }, [])
  return (
    <div id="admin-refunds" style={{ padding: 24 }}>
      <h3>Admin — Refunds</h3>
      <table style={{ width: '100%' }}>
        <thead><tr><th>Refund</th><th>Payment</th><th>Amount</th><th>Status</th></tr></thead>
        <tbody>{items.map(r=> <tr key={r.id}><td>{r.id}</td><td>{r.payment_id}</td><td>{r.amount}</td><td>{r.status}</td></tr>)}</tbody>
      </table>
    </div>
  )
}
