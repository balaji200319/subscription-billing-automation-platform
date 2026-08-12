import React, { useEffect, useState } from 'react'
import { get } from '../api'

export default function RetryHistory(){
  const [items, setItems] = useState<any[]>([])
  const [page, setPage] = useState(1)

  async function load(){
    try{
      const d = await get('/api/v1/retries/history?page=' + page)
      setItems(Array.isArray(d) ? d : (d.items || []))
    }catch(e){ setItems([]) }
  }

  useEffect(()=>{ load() }, [page])

  return (
    <div style={{ padding: 24 }}>
      <h2>Payment Retry History</h2>
      <div style={{ marginTop: 12 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr><th>Payment</th><th>Attempt</th><th>Last Attempt</th><th>Next Attempt</th><th>Status</th></tr>
          </thead>
          <tbody>
            {items.map(it=> (
              <tr key={it.id} style={{ borderTop: '1px solid #eee' }}>
                <td>{it.payment_id}</td>
                <td>{it.attempt}</td>
                <td>{it.last_attempt_at}</td>
                <td>{it.next_attempt_at}</td>
                <td>{it.status}</td>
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
