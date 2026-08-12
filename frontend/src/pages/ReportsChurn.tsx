import React, { useEffect, useState } from 'react'
import { download, get } from '../api'

export default function ReportsChurn(){
  const [summary, setSummary] = useState<any>(null)
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/reports/churn?range=12'); setSummary(d.summary || d || {}) }catch(e){ setSummary(null) } })() }, [])

  async function exportFmt(fmt: string){
    try {
      await download('/api/v1/reports/churn/export?format=' + fmt, `churn_report.${fmt}`)
    } catch (err: any) {
      alert(err?.detail || err?.message || 'Export failed')
    }
  }

  return (
    <div id="report-churn" style={{ padding: 24 }}>
      <h3>Reports — Churn</h3>
      <div style={{ display: 'flex', gap: 12 }}>
        <div style={{ padding: 12, border: '1px solid #eee' }}>
          <div style={{ fontSize: 12, color: '#666' }}>Churn Rate</div>
          <div style={{ fontSize: 20, fontWeight: 'bold' }}>{summary?.churn_rate ? (summary.churn_rate * 100).toFixed(2) + '%' : 'N/A'}</div>
        </div>
        <div style={{ padding: 12 }}>
          <button onClick={()=> exportFmt('csv')}>Export CSV</button>
          <button onClick={()=> exportFmt('xlsx')}>Export Excel</button>
          <button onClick={()=> exportFmt('pdf')}>Export PDF</button>
        </div>
      </div>
    </div>
  )
}
