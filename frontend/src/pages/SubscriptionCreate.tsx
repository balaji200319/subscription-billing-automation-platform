import React, { useState } from 'react'
import { post } from '../api'

export default function SubscriptionCreate(){
  const [customerId, setCustomerId] = useState('')
  const [planId, setPlanId] = useState('')
  const [trialDays, setTrialDays] = useState(0)
  const [msg, setMsg] = useState('')

  async function submit(e: React.FormEvent){
    e.preventDefault()
    setMsg('')
    try{
      const res = await post('/api/v1/subscriptions', { customer_id: customerId, plan_id: planId, trial_days: Number(trialDays) })
      setMsg('Created: ' + JSON.stringify(res))
    }catch(err:any){ setMsg(err.detail || JSON.stringify(err)) }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Create Subscription</h2>
      <form onSubmit={submit}>
        <div><label>Customer ID</label><input value={customerId} onChange={e=>setCustomerId(e.target.value)} required/></div>
        <div><label>Plan ID</label><input value={planId} onChange={e=>setPlanId(e.target.value)} required/></div>
        <div><label>Trial Days</label><input type="number" value={trialDays} onChange={e=>setTrialDays(Number(e.target.value))} /></div>
        <button type="submit">Create</button>
      </form>
      <p>{msg}</p>
    </div>
  )
}
