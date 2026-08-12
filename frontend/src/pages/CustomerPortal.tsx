import React, { useEffect, useState } from 'react'
import { get, post, put } from '../api'

export default function CustomerPortal(){
  const [profile, setProfile] = useState<any>(null)
  const [subscriptions, setSubscriptions] = useState<any[]>([])
  const [invoices, setInvoices] = useState<any[]>([])
  const [payments, setPayments] = useState<any[]>([])
  const [methods, setMethods] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [editMode, setEditMode] = useState(false)
  const [form, setForm] = useState<any>({})

  async function loadProfile(){
    try{
      const p = await get('/api/v1/portal/profile')
      setProfile(p)
      setForm(p)
      return
    }catch(e){ }
    // fallback: /api/v1/customers/me
    try{ const p2 = await get('/api/v1/customers/me'); setProfile(p2); setForm(p2) }catch(e){ setProfile(null) }
  }

  async function loadSubscriptions(){
    try{
      const s = await get('/api/v1/portal/subscriptions')
      setSubscriptions(s || [])
      return
    }catch(e){}
    try{ const s2 = await get('/api/v1/subscriptions?mine=true'); setSubscriptions(s2.items || s2 || []) }catch(e){ setSubscriptions([]) }
  }

  async function loadInvoices(){
    try{ const inv = await get('/api/v1/portal/invoices'); setInvoices(inv || []) ; return }catch(e){}
    try{ const inv2 = await get('/api/v1/invoices?mine=true'); setInvoices(inv2.items || inv2 || []) }catch(e){ setInvoices([]) }
  }

  async function loadPayments(){
    try{ const p = await get('/api/v1/portal/payments'); setPayments(p || []); return }catch(e){}
    try{ const p2 = await get('/api/v1/payments?mine=true'); setPayments(p2.items || p2 || []) }catch(e){ setPayments([]) }
  }

  async function loadMethods(){
    try{ const m = await get('/api/v1/payment-methods'); setMethods(m || []) }catch(e){ setMethods([]) }
  }

  useEffect(()=>{ (async ()=>{ setLoading(true); await loadProfile(); await Promise.all([loadSubscriptions(), loadInvoices(), loadPayments(), loadMethods()]); setLoading(false); })() }, [])

  async function saveProfile(){
    try{
      await put('/api/v1/portal/profile', form)
      await loadProfile()
      setEditMode(false)
      alert('Profile updated')
    }catch(err:any){ alert('Save failed: ' + (err.detail || JSON.stringify(err))) }
  }

  async function cancelSub(id: string){
    if(!confirm('Cancel subscription?')) return
    try{ await post(`/api/v1/subscriptions/${id}/cancel`, {}); await loadSubscriptions(); alert('Cancelled') }catch(e){ alert('Cancel failed') }
  }

  async function resumeSub(id: string){
    try{ await post(`/api/v1/subscriptions/${id}/resume`, {}); await loadSubscriptions(); alert('Resumed') }catch(e){ alert('Resume failed') }
  }

  async function changePlan(id: string){
    const newPlan = prompt('Enter new plan id or slug')
    if(!newPlan) return
    try{
      const preview = await get(`/api/v1/portal/subscriptions/${id}/proration-preview?new_plan_id=${encodeURIComponent(newPlan)}`)
      const details = [
        `Current plan: ${preview.current_plan_name || preview.current_plan_id}`,
        `New plan: ${preview.new_plan_name}`,
        `Billing cycle: ${preview.billing_cycle}`,
        `Remaining days: ${preview.remaining_days} of ${preview.total_days}`,
        `Remaining old amount: ${preview.remaining_old_amount}`,
        `Remaining new amount: ${preview.remaining_new_amount}`,
        `Credit: ${preview.credit}`,
        `Debit: ${preview.debit}`,
        `Tax: ${preview.tax}`,
        `Total adjustment: ${preview.total_adjustment}`,
      ].join('\n')
      if(!confirm(`Proration preview:\n${details}\n\nApply this plan change?`)) return
      await post(`/api/v1/subscriptions/${id}/change-plan`, { plan_id: newPlan })
      await loadSubscriptions(); alert('Plan changed')
    }catch(err:any){ alert('Change plan failed: ' + (err.detail || JSON.stringify(err))) }
  }

  if(loading) return <div style={{ padding: 24 }}>Loading portal...</div>

  return (
    <div style={{ padding: 24 }}>
      <h2>Customer Portal</h2>
      {!profile ? <div>No profile available</div> : (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <div style={{ padding: 12, border: '1px solid #eee' }}>
            <h3>Profile</h3>
            {!editMode ? (
              <div>
                <div><strong>{profile.name}</strong></div>
                <div>{profile.email}</div>
                <div>{profile.phone}</div>
                <div>{profile.country}</div>
                <div style={{ marginTop: 8 }}><button onClick={()=> setEditMode(true)}>Edit Profile</button></div>
              </div>
            ) : (
              <div>
                <div><label>Name</label><input value={form.name||''} onChange={e=> setForm({...form, name: e.target.value})} /></div>
                <div><label>Email</label><input value={form.email||''} onChange={e=> setForm({...form, email: e.target.value})} /></div>
                <div><label>Phone</label><input value={form.phone||''} onChange={e=> setForm({...form, phone: e.target.value})} /></div>
                <div><label>Billing Address</label><input value={form.billing_address||''} onChange={e=> setForm({...form, billing_address: e.target.value})} /></div>
                <div style={{ marginTop: 8 }}><button onClick={saveProfile}>Save</button> <button onClick={()=> { setEditMode(false); setForm(profile) }}>Cancel</button></div>
              </div>
            )}
          </div>

          <div style={{ padding: 12, border: '1px solid #eee' }}>
            <h3>Payment Methods</h3>
            <ul>
              {methods.map(m=> <li key={m.id}>{m.provider} • {m.card_brand || ''} ****{m.last4} {m.is_default ? '(default)' : ''}</li>)}
            </ul>
          </div>

          <div style={{ gridColumn: '1 / -1', padding: 12, border: '1px solid #eee' }}>
            <h3>Subscriptions</h3>
            <table style={{ width: '100%' }}>
              <thead><tr><th>Plan</th><th>Status</th><th>Start</th><th>End</th><th>Actions</th></tr></thead>
              <tbody>
                {subscriptions.map(s=> (
                  <tr key={s.id}><td>{s.plan_name || s.plan_id}</td><td>{s.status}</td><td>{s.start_date}</td><td>{s.end_date || '-'}</td><td>
                    {s.status === 'active' && <button onClick={()=> changePlan(s.id)}>Change Plan</button>}
                    {s.status === 'active' && <button onClick={()=> cancelSub(s.id)}>Cancel</button>}
                    {s.status === 'cancelled' && <button onClick={()=> resumeSub(s.id)}>Resume</button>}
                  </td></tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ padding: 12, border: '1px solid #eee' }}>
            <h3>Invoices</h3>
            <ul>
              {invoices.map(inv=> <li key={inv.id}>{inv.invoice_number} — {inv.total} — <a href={'/api/v1/invoices/' + inv.id + '/download'} target="_blank" rel="noreferrer">Download</a></li>)}
            </ul>
          </div>

          <div style={{ padding: 12, border: '1px solid #eee' }}>
            <h3>Payments</h3>
            <ul>
              {payments.map(p=> <li key={p.id}>{p.amount} {p.currency} — {p.status} — <a href={'/api/v1/payments/' + p.id + '/receipt'} target="_blank" rel="noreferrer">Receipt</a></li>)}
            </ul>
          </div>

          <div style={{ gridColumn: '1 / -1', padding: 12, border: '1px solid #eee' }}>
            <h3>Notifications</h3>
            <div><a href="#notifications">Open Notifications Panel</a></div>
          </div>

        </div>
      )}
    </div>
  )
}
