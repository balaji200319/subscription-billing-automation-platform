import React, { useEffect, useState } from 'react'
import { download, get } from '../api'

export default function ReportsFailedPayments(){
  const [items, setItems] = useState<any[]>([])
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/reports/failed-payments?range=30'); setItems(d.items || d || []) }catch(e){ setItems([]) } })() }, [])

  async function exportFmt(fmt: string){
    try {
      await download('/api/v1/reports/failed-payments/export?format=' + fmt, `failed_payments_report.${fmt}`)
    } catch (err: any) {
      alert(err?.detail || err?.message || 'Export failed')
    }
  }

  return (
    <div id="report-failed-payments" style={{ padding: 24 }}>
      <h3>Reports — Failed Payments</h3>
      <div style={{ marginBottom: 12 }}>
        <button onClick={()=> exportFmt('csv')}>Export CSV</button>
        <button onClick={()=> exportFmt('xlsx')}>Export Excel</button>
        <button onClick={()=> exportFmt('pdf')}>Export PDF</button>
      </div>
      <table style={{ width: '100%' }}>
        <thead><tr><th>Payment</th><th>Invoice</th><th>Amount</th><th>Reason</th><th>When</th></tr></thead>
        <tbody>{items.map(p=> <tr key={p.id}><td>{p.id}</td><td>{p.invoice_id}</td><td>{p.amount}</td><td>{p.failure_reason || ''}</td><td>{p.created_at}</td></tr>)}</tbody>
      </table>
    </div>
  )
}
