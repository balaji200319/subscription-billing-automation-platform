import React, { useEffect, useState } from 'react'
import { get, download } from '../api'

export default function ReportsCoupons(){
  const [rows, setRows] = useState<any[]>([])
  const [message, setMessage] = useState('')

  async function load(){
    try{
      const data = await get('/api/v1/reports/coupons')
      setRows(data || [])
      setMessage('')
    }catch(err:any){ setRows([]); setMessage(err.detail || err.message || 'Could not load coupon report') }
  }

  useEffect(() => { load() }, [])

  async function exportReport(){
    try{
      await download('/api/v1/reports/coupons?export=csv', 'coupon_report.csv')
    }catch(err:any){ setMessage(err.detail || err.message || 'Export failed') }
  }

  return (
    <div style={{ padding: 24 }}>
      <h3>Coupon Reports</h3>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
        <button type='button' onClick={exportReport}>Export Coupon Report</button>
      </div>
      <div style={{ color: 'var(--muted)' }}>{message}</div>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr><th>Code</th><th>Redemptions</th><th>Total Discount</th></tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.coupon_id}>
              <td>{row.coupon_code}</td>
              <td>{row.redemptions}</td>
              <td>{row.total_discount}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
