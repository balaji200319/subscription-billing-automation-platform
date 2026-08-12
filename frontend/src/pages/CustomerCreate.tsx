import React, { useState } from 'react'
import { post } from '../api'

export default function CustomerCreate(){
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [billing, setBilling] = useState('')
  const [shipping, setShipping] = useState('')
  const [country, setCountry] = useState('')
  const [tax, setTax] = useState('')
  const [msg, setMsg] = useState('')

  async function submit(e: React.FormEvent){
    e.preventDefault()
    setMsg('')
    try{
      const body = { name, email, phone, billing_address: billing, shipping_address: shipping, country, tax_id: tax }
      const res = await post('/api/v1/customers', body)
      setMsg('Created ' + res.name)
    }catch(err:any){
      setMsg(err.detail || JSON.stringify(err))
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Create Customer</h2>
      <form onSubmit={submit}>
        <div><label>Name</label><input value={name} onChange={e=>setName(e.target.value)} required/></div>
        <div><label>Email</label><input value={email} onChange={e=>setEmail(e.target.value)} type="email" required/></div>
        <div><label>Phone</label><input value={phone} onChange={e=>setPhone(e.target.value)} /></div>
        <div><label>Billing Address</label><input value={billing} onChange={e=>setBilling(e.target.value)} /></div>
        <div><label>Shipping Address</label><input value={shipping} onChange={e=>setShipping(e.target.value)} /></div>
        <div><label>Country</label><input value={country} onChange={e=>setCountry(e.target.value)} /></div>
        <div><label>Tax ID</label><input value={tax} onChange={e=>setTax(e.target.value)} /></div>
        <button type="submit">Create</button>
      </form>
      <p>{msg}</p>
    </div>
  )
}
