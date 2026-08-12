import React, { useEffect, useState } from 'react'
import { download, get } from '../api'

export default function ReportsGrowth(){
  const [summary, setSummary] = useState<any>(null)
  const [series, setSeries] = useState<number[]>([])
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/reports/growth?range=12'); setSummary(d.summary || d || {}); if(d.series) setSeries(d.series.map((p:any)=> p.value || 0)) }catch(e){ setSummary(null) } })() }, [])

  async function exportFmt(fmt: string){
    try {
      await download('/api/v1/reports/growth/export?format=' + fmt, `growth_report.${fmt}`)
    } catch (err: any) {
      alert(err?.detail || err?.message || 'Export failed')
    }
  }

  return (
    <div id="report-growth" style={{ padding: 24 }}>
      <h3>Reports — Growth</h3>
      <div style={{ display: 'flex', gap: 12 }}>
        <div style={{ padding: 12, border: '1px solid #eee' }}>
          <div style={{ fontSize: 12, color: '#666' }}>New Customers (period)</div>
          <div style={{ fontSize: 20, fontWeight: 'bold' }}>{summary?.new_customers || 0}</div>
        </div>
        <div style={{ padding: 12 }}>
          <button onClick={()=> exportFmt('csv')}>Export CSV</button>
          <button onClick={()=> exportFmt('xlsx')}>Export Excel</button>
          <button onClick={()=> exportFmt('pdf')}>Export PDF</button>
        </div>
      </div>
      <div style={{ marginTop: 12 }}>
        <svg width={600} height={120}><polyline fill="none" stroke="#10b981" strokeWidth={2} points={series.map((v,i)=> `${i*(600/Math.max(1,series.length-1))},${120 - (v/(Math.max(1, Math.max(...series)||1))*100)}`).join(' ')} /></svg>
      </div>
    </div>
  )
}
