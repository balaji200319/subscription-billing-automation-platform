import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function BillingDashboard(){
  const [stats, setStats] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [runMsg, setRunMsg] = useState('')

  async function load(){
    setLoading(true)
    try{
      const d = await get('/api/v1/admin/billing-dashboard')
      setStats(d)
    }catch(e){ setStats(null) }
    setLoading(false)
  }

  useEffect(()=>{ load() }, [])

  async function runBilling(){
    setRunMsg('Scheduling...')
    try{
      const r = await post('/api/v1/billing/run', {})
      setRunMsg('Billing run requested')
    }catch(err:any){ setRunMsg('Failed: ' + (err.detail || JSON.stringify(err))) }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Billing Dashboard</h2>
      {loading ? <div>Loading...</div> : (
        <div>
          {!stats ? <div>No data</div> : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12 }}>
              <div style={{ padding: 12, border: '1px solid #eee' }}>
                <h4>Due Invoices</h4>
                <div style={{ fontSize: 24 }}>{stats.due_invoices || 0}</div>
              </div>
              <div style={{ padding: 12, border: '1px solid #eee' }}>
                <h4>Failed Payments</h4>
                <div style={{ fontSize: 24 }}>{stats.failed_payments || 0}</div>
              </div>
              <div style={{ padding: 12, border: '1px solid #eee' }}>
                <h4>Pending Billing Cycles</h4>
                <div style={{ fontSize: 24 }}>{stats.pending_cycles || 0}</div>
              </div>
            </div>
          )}
          <div style={{ marginTop: 12 }}>
            <button onClick={runBilling}>Run Billing Now</button>
            <span style={{ marginLeft: 12 }}>{runMsg}</span>
          </div>
        </div>
      )}
    </div>
  )
}
