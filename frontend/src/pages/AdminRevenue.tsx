import React, { useEffect, useState } from 'react'
import { get } from '../api'

function BigNumber({ label, value }: { label: string, value: any }){
  return <div style={{ padding: 12, border: '1px solid #eee' }}><div style={{ fontSize:12, color:'#666' }}>{label}</div><div style={{ fontSize:20, fontWeight:'bold' }}>${value}</div></div>
}

export default function AdminRevenue(){
  const [summary, setSummary] = useState<any>(null)
  const [series, setSeries] = useState<number[]>([])

  useEffect(()=>{ (async ()=>{ try{ const s = await get('/api/v1/reports/revenue?range=12'); setSummary(s.summary || s); if(s.series) setSeries(s.series.map((p:any)=> p.value || 0)) }catch(e){ } })() }, [])

  return (
    <div id="admin-revenue" style={{ padding: 24 }}>
      <h3>Admin — Revenue</h3>
      <div style={{ display:'flex', gap:12 }}>
        <BigNumber label="Total Revenue" value={summary?.total || 0} />
        <BigNumber label="MRR" value={summary?.mrr || 0} />
        <BigNumber label="ARR" value={summary?.arr || 0} />
      </div>
      <div style={{ marginTop:12 }}>
        <h4>Revenue Series (last 12)</h4>
        <svg width={600} height={120}><polyline fill="none" stroke="#3b82f6" strokeWidth={2} points={series.map((v,i)=> `${i*(600/Math.max(1,series.length-1))},${120 - (v/(Math.max(1, Math.max(...series)||1))*100)}`).join(' ')} /></svg>
      </div>
    </div>
  )
}
