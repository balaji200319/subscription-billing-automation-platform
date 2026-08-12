import React, { Suspense, lazy, useEffect, useState } from 'react'
import { get } from './api'
import { useAuth } from './components/AuthProvider'

const Login = lazy(() => import('./pages/Login'))
const CustomersList = lazy(() => import('./pages/CustomersList'))
const CustomerCreate = lazy(() => import('./pages/CustomerCreate'))
const CustomerProfile = lazy(() => import('./pages/CustomerProfile'))
const CustomerImportExport = lazy(() => import('./pages/CustomerImportExport'))
const SubscriptionCreate = lazy(() => import('./pages/SubscriptionCreate'))
const SubscriptionsList = lazy(() => import('./pages/SubscriptionsList'))
const BillingDashboard = lazy(() => import('./pages/BillingDashboard'))
const BillingCycles = lazy(() => import('./pages/BillingCycles'))
const BillingQueue = lazy(() => import('./pages/BillingQueue'))
const RetryHistory = lazy(() => import('./pages/RetryHistory'))
const InvoicesList = lazy(() => import('./pages/InvoicesList'))
const InvoiceDetails = lazy(() => import('./pages/InvoiceDetails'))
const PaymentsList = lazy(() => import('./pages/PaymentsList'))
const PaymentDetails = lazy(() => import('./pages/PaymentDetails'))
const PaymentMethods = lazy(() => import('./pages/PaymentMethods'))
const NotificationsPanel = lazy(() => import('./pages/NotificationsPanel'))
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'))
const AdminCustomers = lazy(() => import('./pages/AdminCustomers'))
const AdminPlans = lazy(() => import('./pages/AdminPlans'))
const AdminCoupons = lazy(() => import('./pages/AdminCoupons'))
const AdminSubscriptions = lazy(() => import('./pages/AdminSubscriptions'))
const AdminBilling = lazy(() => import('./pages/AdminBilling'))
const AdminInvoices = lazy(() => import('./pages/AdminInvoices'))
const AdminPayments = lazy(() => import('./pages/AdminPayments'))
const AdminRefunds = lazy(() => import('./pages/AdminRefunds'))
const AdminRevenue = lazy(() => import('./pages/AdminRevenue'))
const AdminAuditLogs = lazy(() => import('./pages/AdminAuditLogs'))
const AdminUsersRoles = lazy(() => import('./pages/AdminUsersRoles'))
const AdminSettings = lazy(() => import('./pages/AdminSettings'))
const CustomerPortal = lazy(() => import('./pages/CustomerPortal'))
const ReportsRevenue = lazy(() => import('./pages/ReportsRevenue'))
const ReportsGrowth = lazy(() => import('./pages/ReportsGrowth'))
const ReportsChurn = lazy(() => import('./pages/ReportsChurn'))
const ReportsTaxes = lazy(() => import('./pages/ReportsTaxes'))
const ReportsRefunds = lazy(() => import('./pages/ReportsRefunds'))
const ReportsFailedPayments = lazy(() => import('./pages/ReportsFailedPayments'))
const ReportsCoupons = lazy(() => import('./pages/ReportsCoupons'))

export default function App() {
  const auth = useAuth()
  const [message, setMessage] = useState('Loading...')
  const [viewCustomer, setViewCustomer] = useState<string | null>(null)
  const [viewInvoice, setViewInvoice] = useState<string | null>(null)
  const [viewPayment, setViewPayment] = useState<string | null>(null)
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    const saved = window.localStorage.getItem('theme')
    return saved === 'dark' ? 'dark' : 'light'
  })

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    get('/api/v1/hello')
      .then((d) => setMessage(d?.message || JSON.stringify(d)))
      .catch(() => setMessage('Could not reach backend'))
  }, [])

  return (
    <div className="app-shell">
      <div className="app-header">
        <div>
          <h1>Billing Frontend</h1>
          <p style={{ margin: '8px 0 0', color: 'var(--muted)' }}>Backend communication and page interactions are live.</p>
        </div>
        <div className="control-bar">
          <button type="button" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>Top</button>
          <button type="button" onClick={() => document.getElementById('customers')?.scrollIntoView({ behavior: 'smooth' })}>Customers</button>
          <button type="button" onClick={() => document.getElementById('billing')?.scrollIntoView({ behavior: 'smooth' })}>Billing</button>
          <button type="button" onClick={() => document.getElementById('invoices')?.scrollIntoView({ behavior: 'smooth' })}>Invoices</button>
          <button type="button" onClick={() => document.getElementById('payments')?.scrollIntoView({ behavior: 'smooth' })}>Payments</button>
          <button type="button" onClick={() => document.getElementById('notifications')?.scrollIntoView({ behavior: 'smooth' })}>Notifications</button>
          <button type="button" onClick={() => document.getElementById('admin')?.scrollIntoView({ behavior: 'smooth' })}>Admin</button>
          <button type="button" onClick={() => document.getElementById('portal')?.scrollIntoView({ behavior: 'smooth' })}>Portal</button>
          <button type="button" onClick={() => document.getElementById('reports')?.scrollIntoView({ behavior: 'smooth' })}>Reports</button>
          <button type="button" className="primary" onClick={() => setTheme(t => (t === 'light' ? 'dark' : 'light'))} aria-label="Toggle dark mode">
            {theme === 'light' ? 'Dark Mode' : 'Light Mode'}
          </button>
          {auth.signedIn ? (
            <button type="button" onClick={auth.signOut} style={{ marginLeft: 8 }}>
              Sign out
            </button>
          ) : null}
        </div>
      </div>

      <Suspense fallback={<div className="loading-banner">Loading interface…</div>}>
        <div style={{ marginBottom: 16 }}>
          <div className="badge">Backend says: {message}</div>
        </div>

        <div id="auth" className="section">
          <Login />
        </div>

        {auth.signedIn ? (
          <>
          <div className="badge">Signed in as {auth.userId || 'user'}</div>

          <div className="section" id="customers">
            <CustomerCreate />
          </div>

          <div className="section">
            <CustomerImportExport />
          </div>

          <div className="section">
            <SubscriptionsList />
            <SubscriptionCreate />
          </div>
        </>
      ) : (
        <div className="section">
          <div className="empty-state">Please sign in to access customer, billing, invoice, payment, and admin pages.</div>
        </div>
      )}

      {auth.signedIn ? (
        <>
          <div className="section" id="billing">
            <BillingDashboard />
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
              <div style={{ flex: 1, minWidth: 280 }}><BillingCycles /></div>
              <div style={{ flex: 1, minWidth: 280 }}><BillingQueue /></div>
            </div>
          </div>

          <div className="section" id="retries">
            <RetryHistory />
          </div>

          <div className="section" id="invoices">
            <InvoicesList />
          </div>

          <div className="section" id="admin">
            <AdminDashboard />
          </div>

          <div className="section" id="admin-sections">
            <AdminCustomers />
            <AdminPlans />
            <AdminCoupons />
            <AdminSubscriptions />
            <AdminBilling />
            <AdminInvoices />
            <AdminPayments />
            <AdminRefunds />
            <AdminRevenue />
            <AdminAuditLogs />
            <AdminUsersRoles />
            <AdminSettings />
          </div>

          <div className="section" id="portal">
            <CustomerPortal />
          </div>

          <div className="section" id="reports">
            <ReportsRevenue />
            <ReportsGrowth />
            <ReportsChurn />
            <ReportsTaxes />
            <ReportsRefunds />
            <ReportsFailedPayments />
            <ReportsCoupons />
          </div>

          <div className="section" style={{ marginBottom: 24 }}>
            <h3>Open Invoice</h3>
            <div className="toolbar">
              <label className="field-group">
                <span>Invoice ID</span>
                <input placeholder="invoice id" onChange={e => setViewInvoice(e.target.value)} />
              </label>
            </div>
            {viewInvoice ? <InvoiceDetails id={viewInvoice} /> : null}
          </div>

          <div className="section" id="payments">
            <PaymentsList />
            <div className="toolbar" style={{ marginTop: 16 }}>
              <label className="field-group">
                <span>Payment ID</span>
                <input placeholder="payment id" onChange={e => setViewPayment(e.target.value)} />
              </label>
            </div>
            {viewPayment ? <PaymentDetails id={viewPayment} /> : null}
            <PaymentMethods />
          </div>

          <div className="section" id="notifications">
            <NotificationsPanel />
          </div>

          <div className="section">
            <h3>Open Customer Profile</h3>
            <div className="toolbar">
              <label className="field-group">
                <span>Customer ID</span>
                <input placeholder="customer id" onChange={e => setViewCustomer(e.target.value)} />
              </label>
            </div>
            {viewCustomer ? <CustomerProfile id={viewCustomer} /> : null}
          </div>
        </>
      ) : null}
    </Suspense>
    </div>
  )
}
