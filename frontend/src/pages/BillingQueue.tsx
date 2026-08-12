import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function BillingQueue(){
  const [jobs, setJobs] = useState<any[]>([])

  async function load(){
    try{
      const d = await get('/api/v1/billing/queue')
      setJobs(Array.isArray(d) ? d : (d.items || []))
    }catch(e){ setJobs([]) }
  }

  useEffect(()=>{ load() }, [])

  async function retryJob(id: string){
    try{
      await post('/api/v1/billing/queue/' + id + '/retry', {})
      load()
    }catch(e){ alert('Retry failed') }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Billing Queue</h2>
      <div style={{ marginTop: 12 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr><th>ID</th><th>Type</th><th>Payload</th><th>Attempts</th><th>Action</th></tr>
          </thead>
          <tbody>
            {jobs.map(j=> (
              <tr key={j.id} style={{ borderTop: '1px solid #eee' }}>
                <td>{j.id}</td>
                <td>{j.type}</td>
                <td style={{ maxWidth: 320, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{j.payload}</td>
                <td>{j.attempts || 0}</td>
                <td><button onClick={()=> retryJob(j.id)}>Retry</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
