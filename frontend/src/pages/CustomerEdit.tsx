import React, { useEffect, useState } from 'react'
import { get, put } from '../api'

export default function CustomerEdit({ id }: { id: string }){
  const [customer, setCustomer] = useState<any>(null)
  const [msg, setMsg] = useState('')

  useEffect(()=>{ if(id) load() }, [id])

  async function load(){
    const c = await get('/api/v1/customers/' + id)
    setCustomer(c)
  }

  async function submit(e: React.FormEvent){
    e.preventDefault()
    setMsg('')
    try{
      const body = { name: customer.name, email: customer.email, phone: customer.phone, billing_address: customer.billing_address, shipping_address: customer.shipping_address, country: customer.country, tax_id: customer.tax_id }
      await put('/api/v1/customers/' + id, body)
      setMsg('Saved')
    }catch(err:any){ setMsg(err.detail || JSON.stringify(err)) }
  }

  if(!id) return <div>Select a customer</div>
  if(!customer) return <div>Loading...</div>

  return (
    <div style={{ padding: 24 }}>
      <h2>Edit Customer</h2>
      <form onSubmit={submit}>
        <div><label>Name</label><input value={customer.name} onChange={e=>setCustomer({...customer, name: e.target.value})} required/></div>
        <div><label>Email</label><input value={customer.email} onChange={e=>setCustomer({...customer, email: e.target.value})} /></div>
        <div><label>Phone</label><input value={customer.phone || ''} onChange={e=>setCustomer({...customer, phone: e.target.value})} /></div>
        <div><label>Billing</label><input value={customer.billing_address || ''} onChange={e=>setCustomer({...customer, billing_address: e.target.value})} /></div>
        <div><label>Shipping</label><input value={customer.shipping_address || ''} onChange={e=>setCustomer({...customer, shipping_address: e.target.value})} /></div>
        <div><label>Tax ID</label><input value={customer.tax_id || ''} onChange={e=>setCustomer({...customer, tax_id: e.target.value})} /></div>
        <button type="submit">Save</button>
      </form>
      <p>{msg}</p>
    </div>
  )
}
