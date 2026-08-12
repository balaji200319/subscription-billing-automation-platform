import React, { useEffect, useState } from 'react'
import { del, get, post } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Customer = any

export default function CustomerProfile({ id }: { id: string }){
  const toast = useToast()
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [notes, setNotes] = useState<any[]>([])
  const [newNote, setNewNote] = useState('')
  const [docs, setDocs] = useState<any[]>([])
  const [timeline, setTimeline] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function load(){
    setLoading(true)
    setError(null)
    try{
      const c = await get('/api/v1/customers/' + id)
      setCustomer(c)
      const n = await get('/api/v1/customers/' + id + '/notes')
      setNotes(n)
      const d = await get('/api/v1/customers/' + id + '/documents')
      setDocs(d)
      try{
        const t = await get('/api/v1/customers/' + id + '/timeline')
        if(Array.isArray(t)) setTimeline(t)
      }catch(e){ setTimeline([]) }
    }catch(err:any){
      setError(err.detail || err.message || 'Unable to load customer profile')
      setCustomer(null)
    }finally{
      setLoading(false)
    }
  }

  async function archive(){
    try{
      await post('/api/v1/customers/' + id + '/archive', {})
      toast.push('Customer archived', 'success')
      load()
    }catch(err:any){ toast.push(err.detail || 'Archive failed', 'error') }
  }

  async function restore(){
    try{
      await post('/api/v1/customers/' + id + '/restore', {})
      toast.push('Customer restored', 'success')
      load()
    }catch(err:any){ toast.push(err.detail || 'Restore failed', 'error') }
  }

  async function remove(){
    if(!confirm('Delete customer permanently?')) return
    try{
      await del('/api/v1/customers/' + id)
      toast.push('Customer deleted', 'success')
      setCustomer(null)
    }catch(err:any){ toast.push(err.detail || err.message || 'Delete failed', 'error') }
  }

  useEffect(()=>{ load() }, [id])

  async function addNote(){
    try{
      await post('/api/v1/customers/' + id + '/notes', { body: newNote })
      setNewNote('')
      toast.push('Note added', 'success')
      load()
    }catch(err:any){ toast.push(err.detail || 'Unable to add note', 'error') }
  }

  return (
    <div className="section" aria-busy={loading}>
      <h2>Customer Profile</h2>
      {loading ? (
        <Skeleton rows={6} />
      ) : error ? (
        <div className="error-banner" role="alert">{error}</div>
      ) : !customer ? (
        <div className="empty-state">Customer not found.</div>
      ) : (
        <div>
          <h3>{customer.name}</h3>
          <div>Email: {customer.email}</div>
          <div>Phone: {customer.phone}</div>
          <div>Country: {customer.country}</div>
          <div>Tax ID: {customer.tax_id}</div>

          <div style={{ marginTop: 12 }}>
            <h4>Notes</h4>
            <div className="toolbar" style={{ alignItems: 'flex-start' }}>
              <textarea
                value={newNote}
                onChange={(e) => setNewNote(e.target.value)}
                style={{ flex: 1, minHeight: 100, border: '1px solid var(--border)', borderRadius: 12, padding: 12, background: 'var(--surface)' }}
                aria-label="Add a new note"
              />
              <button type="button" className="primary" onClick={addNote} disabled={!newNote.trim()}>
                Add note
              </button>
            </div>
            <ul>
              {notes.map((n) => (
                <li key={n.id}>{n.body} - {n.created_at}</li>
              ))}
            </ul>
          </div>

          <div style={{ marginTop: 12 }}>
            <h4>Documents</h4>
            <ul>
              {docs.map((d) => (
                <li key={d.id}>
                  <a href={'/uploads/' + d.path} target="_blank" rel="noreferrer">{d.filename}</a>
                </li>
              ))}
            </ul>
          </div>

          <div style={{ marginTop: 12 }}>
            <h4>Activity Timeline</h4>
            <ul>
              {timeline.length === 0 ? <li>No activities</li> : timeline.map((t) => (
                <li key={t.id}>{t.type} - {t.payload} - {t.created_at}</li>
              ))}
            </ul>
          </div>

          <div className="toolbar" style={{ marginTop: 12, gap: 12 }}>
            <button type="button" onClick={archive}>Archive</button>
            <button type="button" onClick={restore}>Restore</button>
            <button type="button" onClick={remove}>Delete</button>
          </div>
        </div>
      )}
    </div>
  )
}
