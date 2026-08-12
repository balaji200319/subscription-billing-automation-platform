import React, { useEffect, useState } from 'react'
import { get, post, put, del, download } from '../api'

const DISCOUNT_TYPES = ['percentage', 'fixed']

export default function AdminCoupons(){
  const [coupons, setCoupons] = useState<any[]>([])
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [sortBy, setSortBy] = useState('code')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [activeFilter, setActiveFilter] = useState('')
  const [message, setMessage] = useState('')
  const [selectedCoupon, setSelectedCoupon] = useState<any | null>(null)
  const [redemptions, setRedemptions] = useState<any[]>([])
  const [dashboard, setDashboard] = useState<any>({})

  const [code, setCode] = useState('')
  const [description, setDescription] = useState('')
  const [discountType, setDiscountType] = useState('percentage')
  const [discountValue, setDiscountValue] = useState('0')
  const [recurring, setRecurring] = useState(false)
  const [active, setActive] = useState(true)
  const [customerId, setCustomerId] = useState('')
  const [planId, setPlanId] = useState('')
  const [expiresAt, setExpiresAt] = useState('')
  const [maxRedemptions, setMaxRedemptions] = useState('')
  const [maxRedemptionsPerCustomer, setMaxRedemptionsPerCustomer] = useState('')

  async function load(){
    setMessage('Loading coupons...')
    try{
      const params = new URLSearchParams({ page: String(page), size: String(size), sort: sortBy + (sortDir === 'desc' ? ':desc' : '') })
      if (search) params.set('search', search)
      if (activeFilter) params.set('active', activeFilter)
      const data = await get('/api/v1/coupons?' + params.toString())
      setCoupons(data.items || [])
      setMessage('')
    }catch(err:any){ setCoupons([]); setMessage(err.detail || err.message || 'Could not load coupons') }
  }

  async function loadDashboard(){
    try{
      const data = await get('/api/v1/reports/coupons')
      setDashboard({ total: data.length, credits: data.reduce((sum:any, row:any) => sum + (row.total_discount || 0), 0) })
    }catch(_){ setDashboard({}) }
  }

  useEffect(() => { load(); loadDashboard() }, [page, size, search, sortBy, sortDir, activeFilter])

  async function resetForm(){
    setSelectedCoupon(null)
    setCode('')
    setDescription('')
    setDiscountType('percentage')
    setDiscountValue('0')
    setRecurring(false)
    setActive(true)
    setCustomerId('')
    setPlanId('')
    setExpiresAt('')
    setMaxRedemptions('')
    setMaxRedemptionsPerCustomer('')
    setMessage('')
    setRedemptions([])
  }

  async function saveCoupon(){
    try{
      const data = {
        code,
        description,
        discount_type: discountType,
        discount_value: parseFloat(discountValue) || 0,
        recurring,
        active,
        customer_id: customerId || undefined,
        plan_id: planId || undefined,
        expires_at: expiresAt || undefined,
        max_redemptions: maxRedemptions ? parseInt(maxRedemptions, 10) : undefined,
        max_redemptions_per_customer: maxRedemptionsPerCustomer ? parseInt(maxRedemptionsPerCustomer, 10) : undefined,
      }
      if (selectedCoupon){
        await put(`/api/v1/coupons/${selectedCoupon.id}`, data)
        setMessage('Coupon updated')
      } else {
        await post('/api/v1/coupons', data)
        setMessage('Coupon created')
      }
      resetForm()
      load()
      loadDashboard()
    }catch(err:any){ setMessage(err.detail || err.message || 'Save failed') }
  }

  async function editCoupon(coupon:any){
    setSelectedCoupon(coupon)
    setCode(coupon.code || '')
    setDescription(coupon.description || '')
    setDiscountType(coupon.discount_type || 'percentage')
    setDiscountValue(coupon.discount_value !== undefined ? String(coupon.discount_value) : '0')
    setRecurring(!!coupon.recurring)
    setActive(!!coupon.active)
    setCustomerId(coupon.customer_id || '')
    setPlanId(coupon.plan_id || '')
    setExpiresAt(coupon.expires_at ? coupon.expires_at.slice(0, 16) : '')
    setMaxRedemptions(coupon.max_redemptions !== undefined && coupon.max_redemptions !== null ? String(coupon.max_redemptions) : '')
    setMaxRedemptionsPerCustomer(coupon.max_redemptions_per_customer !== undefined && coupon.max_redemptions_per_customer !== null ? String(coupon.max_redemptions_per_customer) : '')
    setMessage('')
  }

  async function removeCoupon(id:string){
    try{
      await del(`/api/v1/coupons/${id}`)
      setMessage('Coupon deleted')
      if (selectedCoupon?.id === id) resetForm()
      load()
      loadDashboard()
    }catch(err:any){ setMessage(err.detail || err.message || 'Delete failed') }
  }

  async function viewRedemptions(id:string){
    try{
      const data = await get(`/api/v1/coupons/${id}/redemptions`)
      setRedemptions(data || [])
      setMessage('')
    }catch(err:any){ setRedemptions([]); setMessage(err.detail || err.message || 'Could not load redemptions') }
  }

  async function exportReport(){
    try{
      await download('/api/v1/reports/coupons?export=csv', 'coupon_report.csv')
    }catch(err:any){ setMessage(err.detail || err.message || 'Export failed') }
  }

  return (
    <div id="admin-coupons" style={{ padding: 24 }}>
      <h3>Admin — Coupons</h3>
      <div style={{ marginBottom: 16, display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))' }}>
        <div style={{ padding: 16, border: '1px solid #eee', borderRadius: 6 }}>
          <h4>Coupon Dashboard</h4>
          <div>Total coupons: {coupons.length}</div>
          <div>Live coupon credits: {dashboard.credits?.toFixed ? dashboard.credits.toFixed(2) : (dashboard.credits || 0)}</div>
        </div>
        <div style={{ padding: 16, border: '1px solid #eee', borderRadius: 6 }}>
          <h4>{selectedCoupon ? 'Edit Coupon' : 'Create Coupon'}</h4>
          <div style={{ display: 'grid', gap: 8 }}>
            <label><span>Code</span><input value={code} onChange={e => setCode(e.target.value)} required /></label>
            <label><span>Description</span><input value={description} onChange={e => setDescription(e.target.value)} /></label>
            <label><span>Discount Type</span><select value={discountType} onChange={e => setDiscountType(e.target.value)}>{DISCOUNT_TYPES.map(option => <option key={option} value={option}>{option}</option>)}</select></label>
            <label><span>Discount Value</span><input value={discountValue} onChange={e => setDiscountValue(e.target.value)} /></label>
            <label><span>Recurring</span><select value={recurring ? 'true' : 'false'} onChange={e => setRecurring(e.target.value === 'true')}><option value='true'>Yes</option><option value='false'>No</option></select></label>
            <label><span>Active</span><select value={active ? 'true' : 'false'} onChange={e => setActive(e.target.value === 'true')}><option value='true'>Yes</option><option value='false'>No</option></select></label>
            <label><span>Customer ID</span><input value={customerId} onChange={e => setCustomerId(e.target.value)} /></label>
            <label><span>Plan ID</span><input value={planId} onChange={e => setPlanId(e.target.value)} /></label>
            <label><span>Expires At</span><input type='datetime-local' value={expiresAt} onChange={e => setExpiresAt(e.target.value)} /></label>
            <label><span>Max Redemptions</span><input value={maxRedemptions} onChange={e => setMaxRedemptions(e.target.value)} /></label>
            <label><span>Max Redemptions Per Customer</span><input value={maxRedemptionsPerCustomer} onChange={e => setMaxRedemptionsPerCustomer(e.target.value)} /></label>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button type='button' onClick={saveCoupon}>{selectedCoupon ? 'Update Coupon' : 'Create Coupon'}</button>
              {selectedCoupon ? <button type='button' onClick={resetForm}>Clear</button> : null}
            </div>
            <div style={{ color: 'var(--muted)' }}>{message}</div>
          </div>
        </div>
      </div>

      <div style={{ marginTop: 24, display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))' }}>
        <label><span>Search</span><input value={search} onChange={e => setSearch(e.target.value)} /></label>
        <label><span>Active</span><select value={activeFilter} onChange={e => setActiveFilter(e.target.value)}><option value=''>All</option><option value='true'>Active</option><option value='false'>Inactive</option></select></label>
      </div>

      <div style={{ marginTop: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button type='button' onClick={exportReport}>Export Coupon Report</button>
      </div>

      <table style={{ width: '100%', marginTop: 16, borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th>Code</th><th>Type</th><th>Value</th><th>Recurring</th><th>Active</th><th>Plan</th><th>Customer</th><th>Expires</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {coupons.map(coupon => (
            <tr key={coupon.id}>
              <td>{coupon.code}</td>
              <td>{coupon.discount_type}</td>
              <td>{coupon.discount_value}</td>
              <td>{coupon.recurring ? 'Yes' : 'No'}</td>
              <td>{coupon.active ? 'Yes' : 'No'}</td>
              <td>{coupon.plan_id || '-'}</td>
              <td>{coupon.customer_id || '-'}</td>
              <td>{coupon.expires_at ? coupon.expires_at.split('T')[0] : '-'}</td>
              <td style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                <button type='button' onClick={() => editCoupon(coupon)}>Edit</button>
                <button type='button' onClick={() => removeCoupon(coupon.id)}>Delete</button>
                <button type='button' onClick={() => viewRedemptions(coupon.id)}>History</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {redemptions.length > 0 ? (
        <div style={{ marginTop: 24 }}>
          <h4>Redemption History</h4>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr><th>When</th><th>Customer</th><th>Plan</th><th>Subscription</th><th>Invoice</th><th>Amount</th></tr>
            </thead>
            <tbody>
              {redemptions.map(entry => (
                <tr key={entry.id}>
                  <td>{entry.redeemed_at}</td>
                  <td>{entry.customer_id || '-'}</td>
                  <td>{entry.plan_id || '-'}</td>
                  <td>{entry.subscription_id || '-'}</td>
                  <td>{entry.invoice_id || '-'}</td>
                  <td>{entry.discount_amount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
