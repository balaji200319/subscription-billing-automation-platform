import React from 'react'
import BillingDashboard from './BillingDashboard'
import BillingCycles from './BillingCycles'
import BillingQueue from './BillingQueue'

export default function AdminBilling(){
  return (
    <div id="admin-billing" style={{ padding: 24 }}>
      <h3>Admin — Billing</h3>
      <BillingDashboard />
      <div style={{ display: 'flex', gap: 12 }}>
        <div style={{ flex: 1 }}><BillingCycles /></div>
        <div style={{ flex: 1 }}><BillingQueue /></div>
      </div>
    </div>
  )
}
