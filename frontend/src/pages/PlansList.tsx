import React, { useEffect, useState } from 'react'
import { get } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Plan = {
  id: string
  name: string
  slug: string
  price: number
  billing_cycle: string
}

export default function PlansList(){
  const toast = useToast()
  const [items, setItems] = useState<Plan[]>([])
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [q, setQ] = useState('')
  const [visibility, setVisibility] = useState('')
  const [active, setActive] = useState('')
  const [archived, setArchived] = useState('')
  const [sortBy, setSortBy] = useState<string>('name')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [total, setTotal] = useState(0)

  async function load(nextPage = page){
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams({ page: String(nextPage), size: String(size) })
      if (q) params.set('search', q)
      if (sortBy) params.set('sort', sortBy + (sortDir === 'desc' ? ':desc' : ''))
      const data = await get('/api/v1/plans?' + params.toString())
      setItems(data.items || [])
      setTotal(data.total ?? (data.items?.length ?? 0))
    } catch (err: any) {
      setError(err.detail || err.message || 'Unable to load plans')
      setItems([])
      setTotal(0)
      toast.push('Could not load plans', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load(page) }, [page, sortBy, sortDir, size])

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
      <h2>Plans</h2>

      <div className="toolbar">
        <label className="field-group">
          <span>Search plans</span>
          <input
            aria-label="Search plans"
            placeholder="Search by name or slug"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label className="field-group">
          <span>Active</span>
          <select value={active} onChange={(e) => { setActive(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </label>

        <label className="field-group">
          <span>Archived</span>
          <select value={archived} onChange={(e) => { setArchived(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </label>

        <label className="field-group">
          <span>Visibility</span>
          <select value={visibility} onChange={(e) => { setVisibility(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="public">Public</option>
            <option value="private">Private</option>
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
          <div className="empty-state">No plans available. Add a plan or update the search criteria.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('name')}>
                    Name {sortBy === 'name' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('slug')}>
                    Slug {sortBy === 'slug' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('price')}>
                    Price {sortBy === 'price' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>Billing</th>
                <th>Active</th>
                <th>Archived</th>
                <th>Visibility</th>
              </tr>
            </thead>
            <tbody>
              {items.map((plan) => (
                <tr key={plan.id}>
                  <td>{plan.name}</td>
                  <td>{plan.slug}</td>
                  <td>{plan.price}</td>
                  <td>{plan.billing_cycle}</td>
                  <td>{plan.active ? 'Yes' : 'No'}</td>
                  <td>{plan.archived ? 'Yes' : 'No'}</td>
                  <td>{plan.visibility}</td>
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
        <span>{total} total plans</span>
      </div>
    </div>
  )
}
