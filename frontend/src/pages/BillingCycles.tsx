import React, { useEffect, useState } from 'react'
import { get } from '../api'

export default function BillingCycles(){
  const [cycles, setCycles] = useState<any[]>([])
  const [page, setPage] = useState(1)
  const [size] = useState(20)

  async function load(){
    const params = new URLSearchParams({ page: String(page), size: String(size) })
    try{
      const d = await get('/api/v1/billing/cycles?' + params.toString())
      if(Array.isArray(d)) setCycles(d)
      else { setCycles(d.items || []) }
    }catch(e){ setCycles([]) }
  }

  useEffect(()=>{ load() }, [page])

  return (
    <div style={{ padding: 24 }}>
      <h2>Billing Cycles</h2>
      <div style={{ marginTop: 12 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr><th>Subscription</th><th>Period Start</th><th>Period End</th><th>Due Date</th><th>Invoiced</th></tr>
          </thead>
          <tbody>
            {cycles.map(c=> (
              <tr key={c.id} style={{ borderTop: '1px solid #eee' }}>
                <td>{c.subscription_id}</td>
                <td>{c.period_start}</td>
                <td>{c.period_end}</td>
                <td>{c.due_date}</td>
                <td>{c.invoiced ? 'Yes' : 'No'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div style={{ marginTop: 12 }}>
        <button onClick={()=> setPage(p=> Math.max(1, p-1))}>Prev</button>
        <span style={{ margin: '0 8px' }}>{page}</span>
        <button onClick={()=> setPage(p=> p+1)}>Next</button>
      </div>
    </div>
  )
}
