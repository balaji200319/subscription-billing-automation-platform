import React, { useEffect, useState } from 'react'
import { download, get } from '../api'

export default function ReportsTaxes(){
  const [summary, setSummary] = useState<any>(null)
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/reports/taxes?range=12'); setSummary(d.summary || d || {}) }catch(e){ setSummary(null) } })() }, [])

  async function exportFmt(fmt: string){
    try {
      await download('/api/v1/reports/taxes/export?format=' + fmt, `taxes_report.${fmt}`)
    } catch (err: any) {
      alert(err?.detail || err?.message || 'Export failed')
    }
  }

  return (
    <div id="report-taxes" style={{ padding: 24 }}>
      <h3>Reports — Taxes</h3>
      <div style={{ display:'flex', gap:12 }}>
        <div style={{ padding:12, border:'1px solid #eee' }}>
          <div style={{ fontSize:12, color:'#666' }}>Collected Tax</div>
          <div style={{ fontSize:20, fontWeight:'bold' }}>${summary?.tax_collected || 0}</div>
        </div>
        <div style={{ padding:12 }}>
          <button onClick={()=> exportFmt('csv')}>Export CSV</button>
          <button onClick={()=> exportFmt('xlsx')}>Export Excel</button>
          <button onClick={()=> exportFmt('pdf')}>Export PDF</button>
        </div>
      </div>
    </div>
  )
}
