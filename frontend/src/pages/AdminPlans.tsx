import React, { useEffect, useState } from 'react'
import { get, post, put, del, download } from '../api'

const BILLING_OPTIONS = ['monthly', 'quarterly', 'yearly']
const VISIBILITY_OPTIONS = ['public', 'private']
const PLAN_COLUMNS = [
  { key: 'name', label: 'Name' },
  { key: 'slug', label: 'Slug' },
  { key: 'price', label: 'Price' },
  { key: 'billing_cycle', label: 'Billing' },
  { key: 'active', label: 'Active' },
  { key: 'archived', label: 'Archived' },
  { key: 'visibility', label: 'Visibility' },
  { key: 'version', label: 'Version' },
]

export default function AdminPlans(){
  const [plans, setPlans] = useState<any[]>([])
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [sortBy, setSortBy] = useState('name')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [activeFilter, setActiveFilter] = useState('')
  const [archivedFilter, setArchivedFilter] = useState('')
  const [visibilityFilter, setVisibilityFilter] = useState('')
  const [billingFilter, setBillingFilter] = useState('')
  const [message, setMessage] = useState('')

  const [selectedPlan, setSelectedPlan] = useState<any | null>(null)
  const [history, setHistory] = useState<any[]>([])
  const [auditLogs, setAuditLogs] = useState<any[]>([])

  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [price, setPrice] = useState('0')
  const [setupFee, setSetupFee] = useState('0')
  const [billing, setBilling] = useState('monthly')
  const [trialDays, setTrialDays] = useState('0')
  const [description, setDescription] = useState('')
  const [visibility, setVisibility] = useState('public')
  const [active, setActive] = useState(true)
  const [userLimit, setUserLimit] = useState('')
  const [storageLimit, setStorageLimit] = useState('')
  const [apiLimit, setApiLimit] = useState('')
  const [featureLimits, setFeatureLimits] = useState('{}')
  const [addons, setAddons] = useState('[]')
  const [optionalFeatures, setOptionalFeatures] = useState('[]')
  const [importFile, setImportFile] = useState<File | null>(null)
  const [compareLeft, setCompareLeft] = useState('')
  const [compareRight, setCompareRight] = useState('')
  const [compareResult, setCompareResult] = useState<any>(null)

  async function load(){
    setMessage('Loading plans...')
    try{
      const params = new URLSearchParams({ page: String(page), size: String(size), sort: sortBy + (sortDir === 'desc' ? ':desc' : '') })
      if (search) params.set('search', search)
      if (activeFilter) params.set('active', activeFilter)
      if (archivedFilter) params.set('archived', archivedFilter)
      if (visibilityFilter) params.set('visibility', visibilityFilter)
      if (billingFilter) params.set('billing_cycle', billingFilter)
      params.set('_', String(Date.now()))
      const data = await get('/api/v1/plans?' + params.toString())
      setPlans(data.items || [])
      setMessage('')
    }catch(err:any){
      setPlans([])
      setMessage(err.detail || err.message || 'Could not load plans')
    }
  }

  useEffect(() => { load() }, [page, size, search, sortBy, sortDir, activeFilter, archivedFilter, visibilityFilter, billingFilter])

  async function populateForm(plan: any){
    setSelectedPlan(plan)
    setName(plan.name || '')
    setSlug(plan.slug || '')
    setPrice(plan.price !== undefined && plan.price !== null ? String(plan.price) : '0')
    setSetupFee(plan.setup_fee !== undefined && plan.setup_fee !== null ? String(plan.setup_fee) : '0')
    setBilling(plan.billing_cycle || 'monthly')
    setTrialDays(plan.trial_days !== undefined && plan.trial_days !== null ? String(plan.trial_days) : '0')
    setDescription(plan.description || '')
    setActive(plan.active ?? true)
    setVisibility(plan.visibility || 'public')
    setUserLimit(plan.user_limit !== undefined && plan.user_limit !== null ? String(plan.user_limit) : '')
    setStorageLimit(plan.storage_limit !== undefined && plan.storage_limit !== null ? String(plan.storage_limit) : '')
    setApiLimit(plan.api_limit !== undefined && plan.api_limit !== null ? String(plan.api_limit) : '')
    setFeatureLimits(JSON.stringify(plan.feature_limits || {}, null, 2))
    setAddons(JSON.stringify(plan.addons || [], null, 2))
    setOptionalFeatures(JSON.stringify(plan.optional_features || [], null, 2))
    setHistory([])
    setAuditLogs([])
  }

  function resetForm(){
    setSelectedPlan(null)
    setName('')
    setSlug('')
    setPrice('0')
    setSetupFee('0')
    setBilling('monthly')
    setTrialDays('0')
    setDescription('')
    setActive(true)
    setVisibility('public')
    setUserLimit('')
    setStorageLimit('')
    setApiLimit('')
    setFeatureLimits('{}')
    setAddons('[]')
    setOptionalFeatures('[]')
    setHistory([])
    setAuditLogs([])
  }

  async function savePlan(){
    try{
      const parsedFeatureLimits = featureLimits ? JSON.parse(featureLimits) : {}
      const parsedAddons = addons ? JSON.parse(addons) : []
      const parsedOptionalFeatures = optionalFeatures ? JSON.parse(optionalFeatures) : []
      const data = {
        name,
        slug,
        price: parseFloat(price),
        setup_fee: parseFloat(setupFee),
        billing_cycle: billing,
        trial_days: parseInt(trialDays, 10) || 0,
        description,
        active,
        visibility,
        user_limit: userLimit ? parseInt(userLimit, 10) : undefined,
        storage_limit: storageLimit ? parseInt(storageLimit, 10) : undefined,
        api_limit: apiLimit ? parseInt(apiLimit, 10) : undefined,
        feature_limits: parsedFeatureLimits,
        addons: parsedAddons,
        optional_features: parsedOptionalFeatures,
      }

      if (selectedPlan) {
        await put(`/api/v1/plans/${selectedPlan.id}`, data)
        setMessage('Plan updated')
      } else {
        await post('/api/v1/plans', data)
        setMessage('Plan created')
      }

      resetForm()
      load()
    }catch(err:any){
      setMessage(err.detail || err.message || 'Save failed')
    }
  }

  async function archivePlan(id: string){
    try{
      await post(`/api/v1/plans/${id}/archive`, {})
      if (selectedPlan?.id === id) {
        setSelectedPlan({ ...selectedPlan, archived: true })
      }
      setMessage('Plan archived')
      load()
    }catch(err:any){ setMessage(err.detail || err.message || 'Archive failed') }
  }

  async function restorePlan(id: string){
    try{
      await post(`/api/v1/plans/${id}/restore`, {})
      if (selectedPlan?.id === id) {
        setSelectedPlan({ ...selectedPlan, archived: false })
      }
      setMessage('Plan restored')
      load()
    }catch(err:any){ setMessage(err.detail || err.message || 'Restore failed') }
  }

  async function deletePlan(id: string){
    try{
      await del(`/api/v1/plans/${id}`)
      if (selectedPlan?.id === id) {
        resetForm()
      }
      setMessage('Plan deleted')
      load()
    }catch(err:any){ setMessage(err.detail || err.message || 'Delete failed') }
  }

  async function clonePlan(id: string){
    const newSlug = prompt('Enter slug for cloned plan')
    if (!newSlug) return
    try{
      await post(`/api/v1/plans/${id}/clone`, { slug: newSlug })
      setMessage('Plan cloned successfully')
      load()
    }catch(err:any){ setMessage(err.detail || err.message || 'Clone failed') }
  }

  async function viewHistory(id: string){
    try{
      const result = await get(`/api/v1/plans/${id}/history`)
      setHistory(result || [])
      setMessage('')
    }catch(err:any){ setHistory([]); setMessage(err.detail || err.message || 'Load history failed') }
  }

  async function viewAuditLogs(id: string){
    try{
      const result = await get(`/api/v1/plans/${id}/audit-logs`)
      setAuditLogs(result || [])
      setMessage('')
    }catch(err:any){ setAuditLogs([]); setMessage(err.detail || err.message || 'Load audit logs failed') }
  }

  async function exportPlans(){
    try{
      await download('/api/v1/plans/export.csv', 'plans.csv')
    }catch(err:any){ setMessage(err.detail || err.message || 'Export failed') }
  }

  async function importPlans(e: React.FormEvent){
    e.preventDefault()
    if (!importFile) {
      setMessage('Please choose a file to import')
      return
    }
    const fd = new FormData()
    fd.append('file', importFile)
    try{
      const result = await post('/api/v1/plans/import', fd)
      setMessage('Import completed: ' + JSON.stringify(result))
      setImportFile(null)
      load()
    }catch(err:any){ setMessage(err.detail || err.message || 'Import failed') }
  }

  async function comparePlans(){
    if (!compareLeft || !compareRight) {
      setMessage('Enter two plan IDs to compare')
      return
    }
    try{
      const result = await get(`/api/v1/plans/compare?left=${encodeURIComponent(compareLeft)}&right=${encodeURIComponent(compareRight)}`)
      setCompareResult(result)
      setMessage('')
    }catch(err:any){ setMessage(err.detail || err.message || 'Compare failed') }
  }

  return (
    <div id="admin-plans" style={{ padding: 24 }}>
      <h3>Admin — Plans</h3>

      <div style={{ marginBottom: 16, display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))' }}>
        <label><span>Name</span><input value={name} onChange={e => setName(e.target.value)} /></label>
        <label><span>Slug</span><input value={slug} onChange={e => setSlug(e.target.value)} /></label>
        <label><span>Price</span><input value={price} onChange={e => setPrice(e.target.value)} /></label>
        <label><span>Setup Fee</span><input value={setupFee} onChange={e => setSetupFee(e.target.value)} /></label>
        <label><span>Billing</span><select value={billing} onChange={e => setBilling(e.target.value)}>{BILLING_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}</select></label>
        <label><span>Trial Days</span><input value={trialDays} onChange={e => setTrialDays(e.target.value)} /></label>
        <label><span>Visibility</span><select value={visibility} onChange={e => setVisibility(e.target.value)}>{VISIBILITY_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}</select></label>
        <label><span>Active</span><select value={active ? 'true' : 'false'} onChange={e => setActive(e.target.value === 'true')}><option value='true'>Yes</option><option value='false'>No</option></select></label>
        <label><span>User Limit</span><input value={userLimit} onChange={e => setUserLimit(e.target.value)} /></label>
        <label><span>Storage Limit</span><input value={storageLimit} onChange={e => setStorageLimit(e.target.value)} /></label>
        <label><span>API Limit</span><input value={apiLimit} onChange={e => setApiLimit(e.target.value)} /></label>
      </div>

      <div style={{ marginBottom: 12 }}>
        <label><span>Description</span><textarea value={description} onChange={e => setDescription(e.target.value)} rows={3} /></label>
      </div>
      <div style={{ marginBottom: 12, display: 'grid', gap: 12, gridTemplateColumns: '1fr 1fr'} }>
        <label><span>Feature Limits (JSON)</span><textarea value={featureLimits} onChange={e => setFeatureLimits(e.target.value)} rows={3} /></label>
        <label><span>Add-ons (JSON array)</span><textarea value={addons} onChange={e => setAddons(e.target.value)} rows={3} /></label>
        <label style={{ gridColumn: '1 / -1' }}><span>Optional Features (JSON array)</span><textarea value={optionalFeatures} onChange={e => setOptionalFeatures(e.target.value)} rows={3} /></label>
      </div>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        <button onClick={savePlan}>{selectedPlan ? 'Update Plan' : 'Create Plan'}</button>
        {selectedPlan ? <button type='button' onClick={resetForm}>Cancel edit</button> : null}
        <span>{message}</span>
      </div>
      {selectedPlan ? (
        <div style={{ marginTop: 12, color: 'var(--muted)' }}>
          Editing plan <strong>{selectedPlan.name}</strong> ({selectedPlan.slug})
        </div>
      ) : null}

      <div style={{ marginTop: 24, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button type='button' onClick={exportPlans}>Export Plans</button>
      </div>

      <form onSubmit={importPlans} style={{ marginTop: 16, display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        <input type="file" accept=".csv" onChange={e => setImportFile(e.target.files ? e.target.files[0] : null)} />
        <button type="submit">Import CSV</button>
      </form>

      <div style={{ marginTop: 24, display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))' }}>
        <label><span>Search</span><input value={search} onChange={e => setSearch(e.target.value)} /></label>
        <label><span>Active</span><select value={activeFilter} onChange={e => setActiveFilter(e.target.value)}><option value=''>All</option><option value='true'>Yes</option><option value='false'>No</option></select></label>
        <label><span>Archived</span><select value={archivedFilter} onChange={e => setArchivedFilter(e.target.value)}><option value=''>All</option><option value='true'>Yes</option><option value='false'>No</option></select></label>
        <label><span>Visibility</span><select value={visibilityFilter} onChange={e => setVisibilityFilter(e.target.value)}><option value=''>All</option><option value='public'>Public</option><option value='private'>Private</option></select></label>
        <label><span>Billing</span><select value={billingFilter} onChange={e => setBillingFilter(e.target.value)}><option value=''>All</option>{BILLING_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}</select></label>
      </div>

      <table style={{ width: '100%', marginTop: 16, borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            {PLAN_COLUMNS.map((column) => (
              <th key={column.key} style={{ cursor: 'pointer' }} onClick={() => {
                if (sortBy === column.key) {
                  setSortDir(sortDir === 'asc' ? 'desc' : 'asc')
                } else {
                  setSortBy(column.key)
                  setSortDir('asc')
                }
              }}>
                {column.label}{sortBy === column.key ? (sortDir === 'asc' ? ' ▲' : ' ▼') : ''}
              </th>
            ))}
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {plans.map((plan) => (
            <tr key={plan.id} style={{ background: selectedPlan?.id === plan.id ? 'rgba(0, 128, 255, 0.07)' : undefined }}>
              <td>{plan.name}</td>
              <td>{plan.slug}</td>
              <td>{plan.price}</td>
              <td>{plan.billing_cycle}</td>
              <td>{plan.active ? 'Yes' : 'No'}</td>
              <td>{plan.archived ? 'Yes' : 'No'}</td>
              <td>{plan.visibility}</td>
              <td>{plan.version}</td>
              <td style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                <button type='button' onClick={() => populateForm(plan)}>Edit</button>
                {plan.archived ? (
                  <button type='button' onClick={() => restorePlan(plan.id)}>Restore</button>
                ) : (
                  <button type='button' onClick={() => archivePlan(plan.id)}>Archive</button>
                )}
                <button type='button' onClick={() => clonePlan(plan.id)}>Clone</button>
                <button type='button' onClick={() => deletePlan(plan.id)}>Delete</button>
                <button type='button' onClick={() => viewHistory(plan.id)}>History</button>
                <button type='button' onClick={() => viewAuditLogs(plan.id)}>Audit Logs</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div style={{ marginTop: 12 }}>
        <button type='button' onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1}>Prev</button>
        <span style={{ margin: '0 8px' }}>Page {page}</span>
        <button type='button' onClick={() => setPage((p) => p + 1)}>Next</button>
      </div>

      {history.length > 0 ? (
        <div style={{ marginTop: 24 }}>
          <h4>Plan History</h4>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr>
                <th>Version</th>
                <th>Name</th>
                <th>Slug</th>
                <th>Price</th>
                <th>Billing</th>
                <th>Active</th>
                <th>Visibility</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {history.map((entry) => (
                <tr key={entry.id}>
                  <td>{entry.version}</td>
                  <td>{entry.name}</td>
                  <td>{entry.slug}</td>
                  <td>{entry.price}</td>
                  <td>{entry.billing_cycle}</td>
                  <td>{entry.active ? 'Yes' : 'No'}</td>
                  <td>{entry.visibility}</td>
                  <td>{entry.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {auditLogs.length > 0 ? (
        <div style={{ marginTop: 24 }}>
          <h4>Plan Audit Logs</h4>
          <div style={{ maxHeight: 240, overflow: 'auto', border: '1px solid #eee', padding: 12 }}>
            <ul>
              {auditLogs.map((entry) => (
                <li key={entry.id}>{entry.created_at} — {entry.actor_id || 'system'} — {entry.action} — {entry.detail}</li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}

      <div style={{ marginTop: 24, display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))' }}>
        <label><span>Compare left ID</span><input value={compareLeft} onChange={e => setCompareLeft(e.target.value)} /></label>
        <label><span>Compare right ID</span><input value={compareRight} onChange={e => setCompareRight(e.target.value)} /></label>
        <button type='button' onClick={comparePlans}>Compare Plans</button>
      </div>
      {compareResult ? (
        <div style={{ marginTop: 16 }}>
          <h4>Comparison Result</h4>
          <pre style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(compareResult, null, 2)}</pre>
        </div>
      ) : null}
    </div>
  )
}
