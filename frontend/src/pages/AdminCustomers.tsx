import React from 'react'
import CustomersList from './CustomersList'

export default function AdminCustomers(){
  return (
    <div id="admin-customers" style={{ padding: 24 }}>
      <h3>Admin — Customers</h3>
      <CustomersList />
    </div>
  )
}
