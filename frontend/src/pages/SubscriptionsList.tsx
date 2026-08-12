import React, { useEffect, useState } from 'react'
import { get } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Subscription = {
  id: string
  customer_id?: string
  plan_id?: string
  status?: string
  start_date?: string
}

export default function SubscriptionsList(){
  const toast = useToast()
  const [items, setItems] = useState<Subscription[]>([])
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [q, setQ] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [sortBy, setSortBy] = useState<string>('start_date')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [total, setTotal] = useState(0)

  async function load(nextPage = page){
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams({ page: String(nextPage), size: String(size) })
      if (q) params.set('search', q)
      if (statusFilter) params.set('status', statusFilter)
      if (sortBy) params.set('sort', sortBy + (sortDir === 'desc' ? ':desc' : ''))
      const res = await get('/api/v1/subscriptions?' + params.toString())
      setItems(res.items || [])
      setTotal(res.total ?? (res.items?.length ?? 0))
    } catch (err: any) {
      setError(err.detail || err.message || 'Unable to load subscriptions')
      setItems([])
      setTotal(0)
      toast.push('Could not load subscriptions', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load(page) }, [page, statusFilter, sortBy, sortDir, size])

  function toggleSort(field: string){
    if (sortBy === field) {
      setSortDir((dir) => dir === 'asc' ? 'desc' : 'asc')
    } else {
      setSortBy(field)
      setSortDir('asc')
    }
    setPage(1)
  }

  const totalPages = total ? Math.max(1, Math.ceil(total / size)) : page

  return (
    <div className="section" aria-busy={loading}>
      <h2>Subscriptions</h2>

      <div className="toolbar">
        <label className="field-group">
          <span>Search subscriptions</span>
          <input
            aria-label="Search subscriptions"
            placeholder="Search customer or plan"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label className="field-group">
          <span>Status</span>
          <select value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="active">Active</option>
            <option value="canceled">Canceled</option>
            <option value="past_due">Past due</option>
          </select>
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
      </div>

      {error ? <div className="error-banner" role="alert">{error}</div> : null}

      <div className="table-wrapper">
        {loading ? (
          <Skeleton rows={Math.min(size, 6)} />
        ) : items.length === 0 ? (
          <div className="empty-state">No subscriptions are available. Adjust your filters or try again later.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('customer_id')}>
                    Customer
                    {sortBy === 'customer_id' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('plan_id')}>
                    Plan
                    {sortBy === 'plan_id' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('status')}>
                    Status
                    {sortBy === 'status' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('start_date')}>
                    Start
                    {sortBy === 'start_date' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
              </tr>
            </thead>
            <tbody>
              {items.map((subscription) => (
                <tr key={subscription.id}>
                  <td>{subscription.customer_id || '-'}</td>
                  <td>{subscription.plan_id || '-'}</td>
                  <td>{subscription.status || '-'}</td>
                  <td>{subscription.start_date || '-'}</td>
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
        <span>{total} total subscriptions</span>
      </div>
    </div>
  )
}
