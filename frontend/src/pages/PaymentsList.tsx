import React, { useEffect, useState } from 'react'
import { download, get, post } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Payment = {
  id: string
  invoice_id?: string
  amount?: number
  currency?: string
  status?: string
  provider?: string
  created_at?: string
}

export default function PaymentsList(){
  const toast = useToast()
  const [items, setItems] = useState<Payment[]>([])
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [q, setQ] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [selected, setSelected] = useState<string[]>([])
  const [sortBy, setSortBy] = useState<string>('created_at')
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
      const data = await get('/api/v1/payments?' + params.toString())
      setItems(data.items || data || [])
      setTotal(data.total ?? (Array.isArray(data) ? data.length : 0))
    } catch (err: any) {
      setError(err.detail || err.message || 'Unable to load payments')
      setItems([])
      setTotal(0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load(page) }, [page, statusFilter, sortBy, sortDir, size])

  function toggleSelect(id: string){
    setSelected((current) => current.includes(id) ? current.filter((selectedId) => selectedId !== id) : [...current, id])
  }

  function toggleSelectAll(){
    setSelected((current) => current.length === items.length ? [] : items.map((payment) => payment.id))
  }

  function toggleSort(field: string){
    if (sortBy === field){
      setSortDir((dir) => dir === 'asc' ? 'desc' : 'asc')
    } else {
      setSortBy(field)
      setSortDir('asc')
    }
    setPage(1)
  }

  async function refund(id: string){
    const amount = window.prompt('Refund amount (leave blank for full):')
    try {
      await post('/api/v1/payments/' + id + '/refund', { amount: amount || undefined })
      toast.push('Refund requested', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Refund failed', 'error')
    }
  }

  async function downloadReceipt(id: string){
    try {
      await download('/api/v1/payments/' + id + '/receipt', 'receipt_' + id + '.pdf')
      toast.push('Receipt download started', 'success')
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Receipt failed', 'error')
    }
  }

  async function downloadSelectedReceipts(){
    if (selected.length === 0) {
      toast.push('Select payments to download receipts', 'info')
      return
    }

    for (const id of selected) {
      await downloadReceipt(id)
    }
  }

  const totalPages = total ? Math.max(1, Math.ceil(total / size)) : page

  return (
    <div className="section" aria-busy={loading}>
      <h2>Payments</h2>

      <div className="toolbar">
        <label className="field-group">
          <span>Search payments</span>
          <input
            aria-label="Search payments"
            placeholder="Search by id, invoice, or provider"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label className="field-group">
          <span>Status</span>
          <select value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="succeeded">Succeeded</option>
            <option value="failed">Failed</option>
            <option value="pending">Pending</option>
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

      <div className="toolbar" style={{ justifyContent: 'space-between' }}>
        <button type="button" onClick={downloadSelectedReceipts} disabled={selected.length === 0}>
          Download selected receipts
        </button>
        <span className="badge">{selected.length} selected</span>
      </div>

      {error ? <div className="error-banner" role="alert">{error}</div> : null}

      <div className="table-wrapper">
        {loading ? (
          <Skeleton rows={Math.min(size, 6)} />
        ) : items.length === 0 ? (
          <div className="empty-state">No payments matched your search. Try broadening the filters.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: 32 }}>
                  <input type="checkbox" aria-label="Select all payments" checked={selected.length > 0 && selected.length === items.length} onChange={toggleSelectAll} />
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('created_at')}>
                    Created {sortBy === 'created_at' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>ID</th>
                <th>Invoice</th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('amount')}>
                    Amount {sortBy === 'amount' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>Status</th>
                <th>Provider</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((payment) => (
                <tr key={payment.id}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Select payment ${payment.id}`}
                      checked={selected.includes(payment.id)}
                      onChange={() => toggleSelect(payment.id)}
                    />
                  </td>
                  <td>{payment.created_at || '-'}</td>
                  <td>{payment.id}</td>
                  <td>{payment.invoice_id || '-'}</td>
                  <td>{payment.amount != null ? `${payment.amount} ${payment.currency || ''}` : '-'}</td>
                  <td>{payment.status || '-'}</td>
                  <td>{payment.provider || '-'}</td>
                  <td style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    <button type="button" onClick={() => downloadReceipt(payment.id)}>
                      Receipt
                    </button>
                    {payment.status === 'succeeded' && (
                      <button type="button" onClick={() => refund(payment.id)}>
                        Refund
                      </button>
                    )}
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
        <span>{total} total payments</span>
      </div>
    </div>
  )
}
