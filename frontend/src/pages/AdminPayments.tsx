import React from 'react'
import PaymentsList from './PaymentsList'

export default function AdminPayments(){
  return (
    <div id="admin-payments" style={{ padding: 24 }}>
      <h3>Admin — Payments</h3>
      <PaymentsList />
    </div>
  )
}
