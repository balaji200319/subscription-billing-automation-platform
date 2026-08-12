import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function PaymentDetails({ id }: { id: string }){
  const [payment, setPayment] = useState<any>(null)
  const [msg, setMsg] = useState('')

  async function load(){
    try{ const d = await get('/api/v1/payments/' + id); setPayment(d) }catch(e){ setPayment(null) }
  }

  useEffect(()=>{ if(id) load() }, [id])

  async function refund(){
    const amount = prompt('Refund amount (blank for full)')
    try{ await post('/api/v1/payments/' + id + '/refund', { amount: amount || undefined }); setMsg('Refund requested'); load() }catch(e){ setMsg('Refund failed') }
  }

  if(!id) return <div>Select payment</div>
  if(!payment) return <div>Loading...</div>

  return (
    <div style={{ padding: 24 }}>
      <h2>Payment {payment.id}</h2>
      <div>Invoice: {payment.invoice_id}</div>
      <div>Amount: {payment.amount} {payment.currency}</div>
      <div>Status: {payment.status}</div>
      <div>Provider: {payment.provider}</div>
      <div>Txn ID: {payment.provider_txn_id}</div>
      <div style={{ marginTop: 12 }}>
        <button onClick={refund}>Refund</button>
        <a href={'/api/v1/payments/' + id + '/receipt'} target="_blank" rel="noreferrer">Receipt</a>
      </div>
      <p>{msg}</p>
    </div>
  )
}
