import React, { useEffect, useState } from 'react'
import { get } from '../api'

function Sparkline({ data = [], color = '#3b82f6', width = 120, height = 30 }: { data?: number[], color?: string, width?: number, height?: number }){
  if(!data || data.length === 0) return <svg width={width} height={height}><polyline fill="none" stroke={color} points="" /></svg>
  const max = Math.max(...data)
  const min = Math.min(...data)
  const range = max - min || 1
  const step = width / Math.max(1, data.length - 1)
  const points = data.map((v,i)=> `${i*step},${height - ((v - min)/range)*height}`).join(' ')
  return <svg width={width} height={height}><polyline fill="none" stroke={color} strokeWidth={2} points={points} /></svg>
}

export default function AdminDashboard(){
  const [stats, setStats] = useState<any>(null)
  const [mrrSeries, setMrrSeries] = useState<number[]>([])
  const [revenueSeries, setRevenueSeries] = useState<number[]>([])
  const [loading, setLoading] = useState(true)

  async function load(){
    setLoading(true)
    try{
      // primary admin dashboard endpoint
      const d = await get('/api/v1/admin/dashboard')
      setStats(d)
    }catch(e){
      // fallback: fetch few report endpoints
      try{
        const r = await get('/api/v1/reports/revenue?range=30')
        setStats({ revenue: r.total || 0 })
      }catch(err){ setStats(null) }
    }

    // series for charts
    try{
      const m = await get('/api/v1/reports/mrr?range=12')
      if(m && m.series) setMrrSeries(m.series.map((p:any)=> p.value || 0))
    }catch(_){}
    try{
      const r2 = await get('/api/v1/reports/revenue?range=12')
      if(r2 && r2.series) setRevenueSeries(r2.series.map((p:any)=> p.value || 0))
    }catch(_){}

    setLoading(false)
  }

  useEffect(()=>{ load() }, [])

  return (
    <div id="admin" style={{ padding: 24 }}>
      <h2>Admin Dashboard</h2>
      {loading ? <div>Loading...</div> : (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12 }}>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <div style={{ fontSize: 12, color: '#666' }}>MRR</div>
              <div style={{ fontSize: 20, fontWeight: 'bold' }}>${stats?.mrr || 0}</div>
              <div style={{ marginTop: 6 }}><Sparkline data={mrrSeries} /></div>
            </div>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <div style={{ fontSize: 12, color: '#666' }}>ARR</div>
              <div style={{ fontSize: 20, fontWeight: 'bold' }}>${stats?.arr || 0}</div>
            </div>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <div style={{ fontSize: 12, color: '#666' }}>Active Customers</div>
              <div style={{ fontSize: 20, fontWeight: 'bold' }}>{stats?.active_customers || 0}</div>
            </div>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <div style={{ fontSize: 12, color: '#666' }}>Failed Payments</div>
              <div style={{ fontSize: 20, fontWeight: 'bold' }}>{stats?.failed_payments || 0}</div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 12, marginTop: 12 }}>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <h4>Revenue (last 12)</h4>
              <Sparkline data={revenueSeries} width={400} height={80} />
              <div style={{ marginTop: 8 }}>
                <strong>Total:</strong> ${stats?.revenue_total || 0}
                <span style={{ marginLeft: 12 }}><strong>Growth:</strong> {stats?.growth_pct ? stats.growth_pct + '%' : 'N/A'}</span>
              </div>
            </div>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <h4>Quick Links</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <a href="#customers">Customers</a>
                <a href="#plans">Plans</a>
                <a href="#subscriptions">Subscriptions</a>
                <a href="#billing">Billing</a>
                <a href="#invoices">Invoices</a>
                <a href="#payments">Payments</a>
                <a href="#notifications">Notifications</a>
                <a href="#settings">Settings</a>
              </div>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginTop: 12 }}>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <h4>Recent Invoices</h4>
              <table style={{ width: '100%' }}>
                <thead><tr><th>#</th><th>Customer</th><th>Total</th><th>Status</th></tr></thead>
                <tbody>
                  {(stats?.recent_invoices || []).map((inv:any)=> (
                    <tr key={inv.id}><td>{inv.invoice_number}</td><td>{inv.customer_id}</td><td>{inv.total}</td><td>{inv.status}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div style={{ padding: 12, border: '1px solid #eee' }}>
              <h4>Recent Failed Payments</h4>
              <table style={{ width: '100%' }}>
                <thead><tr><th>Payment</th><th>Invoice</th><th>Amount</th><th>When</th></tr></thead>
                <tbody>
                  {(stats?.recent_failed_payments || []).map((p:any)=> (
                    <tr key={p.id}><td>{p.id}</td><td>{p.invoice_id}</td><td>{p.amount}</td><td>{p.created_at}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div style={{ marginTop: 12, padding: 12, border: '1px solid #eee' }}>
            <h4>Audit Logs</h4>
            <div style={{ maxHeight: 200, overflow: 'auto' }}>
              <ul>
                {(stats?.audit_logs || []).map((a:any)=> <li key={a.id}>{a.action} — {a.detail} ({a.created_at})</li>)}
              </ul>
            </div>
          </div>

        </div>
      )}
    </div>
  )
}
