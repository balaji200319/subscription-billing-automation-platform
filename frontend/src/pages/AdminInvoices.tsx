import React from 'react'
import InvoicesList from './InvoicesList'

export default function AdminInvoices(){
  return (
    <div id="admin-invoices" style={{ padding: 24 }}>
      <h3>Admin — Invoices</h3>
      <InvoicesList />
    </div>
  )
}
