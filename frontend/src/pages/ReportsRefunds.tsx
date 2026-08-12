import React, { useEffect, useState } from 'react'
import { download, get } from '../api'

export default function ReportsRefunds(){
  const [items, setItems] = useState<any[]>([])
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/reports/refunds?range=30'); setItems(d.items || d || []) }catch(e){ setItems([]) } })() }, [])

  async function exportFmt(fmt: string){
    try {
      await download('/api/v1/reports/refunds/export?format=' + fmt, `refunds_report.${fmt}`)
    } catch (err: any) {
      alert(err?.detail || err?.message || 'Export failed')
    }
  }

  return (
    <div id="report-refunds" style={{ padding: 24 }}>
      <h3>Reports — Refunds</h3>
      <div style={{ marginBottom: 12 }}>
        <button onClick={()=> exportFmt('csv')}>Export CSV</button>
        <button onClick={()=> exportFmt('xlsx')}>Export Excel</button>
        <button onClick={()=> exportFmt('pdf')}>Export PDF</button>
      </div>
      <table style={{ width: '100%' }}>
        <thead><tr><th>Refund</th><th>Payment</th><th>Amount</th><th>Status</th><th>When</th></tr></thead>
        <tbody>{items.map(r=> <tr key={r.id}><td>{r.id}</td><td>{r.payment_id}</td><td>{r.amount}</td><td>{r.status}</td><td>{r.created_at}</td></tr>)}</tbody>
      </table>
    </div>
  )
}
