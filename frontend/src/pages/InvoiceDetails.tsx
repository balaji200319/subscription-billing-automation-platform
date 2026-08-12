import React, { useEffect, useState } from 'react'
import { download, get, post } from '../api'

export default function InvoiceDetails({ id }: { id: string }){
  const [invoice, setInvoice] = useState<any>(null)
  const [msg, setMsg] = useState('')

  async function load(){
    try{
      const d = await get('/api/v1/invoices/' + id)
      setInvoice(d)
    }catch(e){ setInvoice(null) }
  }

  useEffect(()=>{ if(id) load() }, [id])

  async function downloadInvoice(){
    try {
      await download('/api/v1/invoices/' + id + '/download', 'invoice_' + id + '.pdf')
      setMsg('Download started')
    } catch (err: any) {
      setMsg(err.detail || err.message || 'Download failed')
    }
  }

  async function sendEmail(){
    try{ await post('/api/v1/invoices/' + id + '/send', {}); setMsg('Email queued') }catch(e){ setMsg('Send failed') }
  }

  async function markPaid(){
    try{ await post('/api/v1/invoices/' + id + '/mark-paid', {}); load(); setMsg('Marked paid') }catch(e){ setMsg('Failed') }
  }

  async function createCredit(){
    const body = { amount: 0, reason: 'Credit note' }
    try{ await post('/api/v1/invoices/' + id + '/credit', body); setMsg('Credit created'); load() }catch(e){ setMsg('Credit failed') }
  }

  async function createDebit(){
    const body = { amount: 0, reason: 'Debit note' }
    try{ await post('/api/v1/invoices/' + id + '/debit', body); setMsg('Debit created'); load() }catch(e){ setMsg('Debit failed') }
  }

  if(!id) return <div>Select invoice</div>
  if(!invoice) return <div>Loading...</div>

  return (
    <div style={{ padding: 24 }}>
      <h2>Invoice {invoice.invoice_number}</h2>
      <div>Customer: {invoice.customer_id}</div>
      <div>Issued: {invoice.issued_at}</div>
      <div>Due: {invoice.due_date}</div>
      <div>Status: {invoice.status}</div>
      <h4>Items</h4>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th>Description</th><th>Qty</th><th>Unit</th><th>Total</th></tr></thead>
        <tbody>
          {invoice.items && invoice.items.map((it:any)=> (
            <tr key={it.id}><td>{it.description}</td><td>{it.quantity}</td><td>{it.unit_price}</td><td>{it.total}</td></tr>
          ))}
        </tbody>
      </table>
      <div style={{ marginTop: 12 }}>
        <div>Subtotal: {invoice.subtotal}</div>
        <div>Tax: {invoice.tax}</div>
        <div>Total: {invoice.total}</div>
      </div>
      <div style={{ marginTop: 12 }}>
        <button onClick={downloadInvoice}>Preview / Download</button>
        <button onClick={sendEmail}>Email Invoice</button>
        {invoice.status !== 'paid' && <button onClick={markPaid}>Mark Paid</button>}
        <button onClick={createCredit}>Create Credit Note</button>
        <button onClick={createDebit}>Create Debit Note</button>
      </div>
      <p>{msg}</p>
    </div>
  )
}
