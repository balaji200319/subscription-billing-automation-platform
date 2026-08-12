import React, { useEffect, useState } from 'react'
import { get, post } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

const TYPES = ['all', 'email', 'sms', 'push', 'in-app']

export default function NotificationsPanel(){
  const toast = useToast()
  const [activeTab, setActiveTab] = useState<string>('all')
  const [items, setItems] = useState<any[]>([])
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<string[]>([])
  const [total, setTotal] = useState(0)

  async function load(nextPage = page){
    setLoading(true)
    setError(null)
    try{
      const params = new URLSearchParams({ page: String(nextPage), size: String(size) })
      if(activeTab !== 'all') params.set('type', activeTab)
      const res = await get('/api/v1/notifications?' + params.toString())
      if(Array.isArray(res)){
        setItems(res)
        setTotal(res.length)
      } else {
        setItems(res.items || [])
        setTotal(res.total ?? (res.items?.length ?? 0))
      }
    }catch(err:any){
      setError(err.detail || err.message || 'Unable to load notifications')
      setItems([])
      setTotal(0)
    }
    setLoading(false)
  }

  useEffect(()=>{ load(page) }, [activeTab, page, size])

  function toggleSelect(id: string){ setSelected(s=> s.includes(id) ? s.filter(x=> x!==id) : [...s, id]) }

  function toggleSelectAll(){ setSelected(s=> s.length === items.length ? [] : items.map((item) => item.id)) }

  async function markRead(id: string){
    try{
      await post('/api/v1/notifications/' + id + '/read', {})
      toast.push('Notification marked as read', 'success')
      load(page)
    }catch(err:any){ toast.push(err.detail || 'Mark read failed', 'error') }
  }

  async function resend(id: string){
    try{
      await post('/api/v1/notifications/' + id + '/resend', {})
      toast.push('Resend queued', 'success')
    }catch(err:any){ toast.push(err.detail || 'Resend failed', 'error') }
  }

  async function bulkDelete(){
    if(selected.length === 0){
      toast.push('Select notifications to delete', 'info')
      return
    }
    if(!confirm('Delete selected notifications?')) return
    try{
      await post('/api/v1/notifications/bulk-delete', { ids: selected })
      setSelected([])
      toast.push('Selected notifications deleted', 'success')
      load(page)
    }catch(err:any){ toast.push(err.detail || 'Delete failed', 'error') }
  }

  const totalPages = total ? Math.max(1, Math.ceil(total / size)) : page

  return (
    <div className="section" aria-busy={loading}>
      <h2>Notifications</h2>

      <div className="toolbar" style={{ flexWrap: 'wrap' }}>
        {TYPES.map(t=> (
          <button
            key={t}
            type="button"
            onClick={()=>{ setActiveTab(t); setPage(1) }}
            className={activeTab === t ? 'primary' : undefined}
            aria-pressed={activeTab === t}
          >
            {t.toUpperCase()}
          </button>
        ))}
      </div>

      <div className="toolbar">
        <button type="button" onClick={bulkDelete} disabled={selected.length===0}>
          Delete selected
        </button>
        <div className="field-group" style={{ flex: '0 0 auto' }}>
          <span>Page size</span>
          <select value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(1) }}>
            <option value={10}>10 per page</option>
            <option value={20}>20 per page</option>
            <option value={50}>50 per page</option>
          </select>
        </div>
        <span className="badge">{selected.length} selected</span>
      </div>

      {error ? <div className="error-banner" role="alert">{error}</div> : null}

      <div className="table-wrapper">
        {loading ? (
          <Skeleton rows={Math.min(size, 6)} />
        ) : items.length === 0 ? (
          <div className="empty-state">No notifications in this category.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: 32 }}>
                  <input type="checkbox" aria-label="Select all notifications" checked={selected.length > 0 && selected.length === items.length} onChange={toggleSelectAll} />
                </th>
                <th>Type</th>
                <th>To / User</th>
                <th>Summary</th>
                <th>Status</th>
                <th>When</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((n) => (
                <tr key={n.id}>
                  <td>
                    <input
                      type="checkbox"
                      checked={selected.includes(n.id)}
                      onChange={() => toggleSelect(n.id)}
                      aria-label={`Select notification ${n.id}`}
                    />
                  </td>
                  <td>{n.type}</td>
                  <td>{n.to || n.user_id || n.customer_id || '-'}</td>
                  <td style={{ maxWidth: 400, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={n.payload || n.message || ''}>
                    {n.payload || n.message || ''}
                  </td>
                  <td>{n.status || (n.sent_at ? 'sent' : 'pending')}</td>
                  <td>{n.created_at}</td>
                  <td style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    <button type="button" onClick={() => markRead(n.id)}>Mark read</button>
                    <button type="button" onClick={() => resend(n.id)}>Resend</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="pagination">
        <button type="button" onClick={()=> setPage(p=> Math.max(1, p-1))} disabled={page <= 1}>Prev</button>
        <span>Page {page} of {totalPages}</span>
        <button type="button" onClick={()=> setPage(p=> Math.min(totalPages, p+1))} disabled={page >= totalPages}>Next</button>
        <span>{total} total notifications</span>
      </div>
    </div>
  )
}
