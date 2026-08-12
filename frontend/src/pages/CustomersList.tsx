import React, { useEffect, useState } from 'react'
import { del, download, get, post } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Customer = {
  id: string
  name: string
  email: string
  country?: string
  archived?: boolean
}

export default function CustomersList(){
  const toast = useToast()
  const [items, setItems] = useState<Customer[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [q, setQ] = useState('')
  const [archived, setArchived] = useState(false)
  const [sortBy, setSortBy] = useState<string>('name')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [selected, setSelected] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function load(nextPage = page){
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams({ page: String(nextPage), size: String(size) })
      if (q) params.set('search', q)
      if (archived) params.set('archived', 'true')
      if (sortBy) params.set('sort', sortBy + (sortDir === 'desc' ? ':desc' : ''))
      const data = await get('/api/v1/customers?' + params.toString())
      setItems(data.items || [])
      setTotal(data.total ?? (data.items?.length ?? 0))
    } catch (err: any) {
      setError(err.detail || err.message || 'Unable to load customers. Please try again.')
      setItems([])
      setTotal(0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load(page)
  }, [page, archived, sortBy, sortDir, size])

  function toggleSort(field: string){
    if (sortBy === field){
      setSortDir((direction) => direction === 'asc' ? 'desc' : 'asc')
    } else {
      setSortBy(field)
      setSortDir('asc')
    }
    setPage(1)
  }

  async function archiveCustomer(id: string){
    try {
      await post('/api/v1/customers/' + id + '/archive', {})
      toast.push('Customer archived', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || 'Archive failed', 'error')
    }
  }

  async function restoreCustomer(id: string){
    try {
      await post('/api/v1/customers/' + id + '/restore', {})
      toast.push('Customer restored', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || 'Restore failed', 'error')
    }
  }

  async function deleteCustomer(id: string){
    if (!confirm('Delete customer permanently?')) return
    try {
      await del('/api/v1/customers/' + id)
      toast.push('Customer deleted', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || 'Delete failed', 'error')
    }
  }

  function toggleSelect(id: string){
    setSelected((previous) => previous.includes(id) ? previous.filter((selectedId) => selectedId !== id) : [...previous, id])
  }

  function toggleSelectAll(){
    setSelected((previous) => previous.length === items.length ? [] : items.map((customer) => customer.id))
  }

  async function bulkExport(){
    if (selected.length === 0){
      toast.push('Select at least one customer', 'info')
      return
    }

    try {
      await download('/api/v1/customers/export.csv?ids=' + selected.join(','), 'customers_export.csv')
      toast.push('Export started', 'success')
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Export failed', 'error')
    }
  }

  const totalPages = total ? Math.max(1, Math.ceil(total / size)) : page

  return (
    <div className="section" aria-busy={loading}>
      <h2>Customers</h2>

      <div className="toolbar">
        <label className="field-group">
          <span>Search customers</span>
          <input
            aria-label="Search customers"
            placeholder="Search by name, email, or country"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label className="field-group">
          <span>Page size</span>
          <select value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(1) }}>
            <option value={10}>10 per page</option>
            <option value={20}>20 per page</option>
            <option value={50}>50 per page</option>
          </select>
        </label>

        <button type="button" className="primary" onClick={() => { setPage(1); load(1) }}>
          Search
        </button>

        <label className="field-group" style={{ flex: '0 0 auto' }}>
          <span>Show archived</span>
          <input type="checkbox" checked={archived} onChange={(e) => { setArchived(e.target.checked); setPage(1) }} />
        </label>
      </div>

      <div className="toolbar" style={{ justifyContent: 'space-between' }}>
        <button type="button" onClick={bulkExport} disabled={selected.length === 0}>
          Export selected
        </button>
        <span className="badge">{selected.length} selected</span>
      </div>

      {error ? <div className="error-banner" role="alert">{error}</div> : null}

      <div className="table-wrapper">
        {loading ? (
          <Skeleton rows={Math.min(size, 6)} />
        ) : items.length === 0 ? (
          <div className="empty-state">No customers found. Adjust your search or filter to see more results.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: 32 }}>
                  <input type="checkbox" aria-label="Select all customers" checked={selected.length > 0 && selected.length === items.length} onChange={toggleSelectAll} />
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('name')} aria-label="Sort by name">
                    Name {sortBy === 'name' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('email')} aria-label="Sort by email">
                    Email {sortBy === 'email' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('country')} aria-label="Sort by country">
                    Country {sortBy === 'country' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((customer) => (
                <tr key={customer.id}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Select ${customer.name}`}
                      checked={selected.includes(customer.id)}
                      onChange={() => toggleSelect(customer.id)}
                    />
                  </td>
                  <td>{customer.name}</td>
                  <td>{customer.email}</td>
                  <td>{customer.country || '-'}</td>
                  <td style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    <button type="button" onClick={() => window.location.assign('/#profile?' + customer.id)}>Profile</button>
                    {!customer.archived ? (
                      <button type="button" onClick={() => archiveCustomer(customer.id)}>Archive</button>
                    ) : (
                      <button type="button" onClick={() => restoreCustomer(customer.id)}>Restore</button>
                    )}
                    <button type="button" onClick={() => deleteCustomer(customer.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="pagination">
        <button type="button" onClick={() => setPage((current) => Math.max(1, current - 1))} disabled={page <= 1}>
          Prev
        </button>
        <span>Page {page} of {totalPages}</span>
        <button type="button" onClick={() => setPage((current) => Math.min(totalPages, current + 1))} disabled={page >= totalPages}>
          Next
        </button>
        <span>{total} total customers</span>
      </div>
    </div>
  )
}
