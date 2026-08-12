import React, { useEffect, useState } from 'react'
import { download, get, post } from '../api'
import { useToast } from '../components/Toast'
import Skeleton from '../components/Skeleton'

type Invoice = {
  id: string
  invoice_number?: string
  customer_id?: string
  total?: string | number
  status?: string
  due_date?: string
}

export default function InvoicesList(){
  const toast = useToast()
  const [items, setItems] = useState<Invoice[]>([])
  const [page, setPage] = useState(1)
  const [size, setSize] = useState(10)
  const [q, setQ] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [selected, setSelected] = useState<string[]>([])
  const [sortBy, setSortBy] = useState<string>('invoice_number')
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
      if (statusFilter) params.set('status', statusFilter)
      if (sortBy) params.set('sort', sortBy + (sortDir === 'desc' ? ':desc' : ''))
      const data = await get('/api/v1/invoices?' + params.toString())
      setItems(data.items || data || [])
      setTotal(data.total ?? (Array.isArray(data) ? data.length : 0))
    } catch (err: any) {
      setError(err.detail || err.message || 'Unable to load invoices')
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
    setSelected((current) => current.length === items.length ? [] : items.map((item) => item.id))
  }

  function toggleSort(field: string){
    if (sortBy === field) {
      setSortDir((dir) => dir === 'asc' ? 'desc' : 'asc')
    } else {
      setSortBy(field)
      setSortDir('asc')
    }
    setPage(1)
  }

  async function downloadInvoice(id: string){
    try {
      await download('/api/v1/invoices/' + id + '/download', 'invoice_' + id + '.pdf')
      toast.push('Invoice download started', 'success')
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Download failed', 'error')
    }
  }

  async function emailInvoice(id: string){
    try {
      await post('/api/v1/invoices/' + id + '/send', {})
      toast.push('Email queued', 'success')
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Send failed', 'error')
    }
  }

  async function markPaid(id: string){
    try {
      await post('/api/v1/invoices/' + id + '/mark-paid', {})
      toast.push('Invoice marked as paid', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Mark paid failed', 'error')
    }
  }

  async function cancelInvoice(id: string){
    try {
      await post('/api/v1/invoices/' + id + '/cancel', {})
      toast.push('Invoice cancelled', 'success')
      await load(page)
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Cancel failed', 'error')
    }
  }

  async function exportSelected(){
    if (selected.length === 0) {
      toast.push('Select invoices before exporting', 'info')
      return
    }

    try {
      await download('/api/v1/invoices/export.csv?ids=' + selected.join(','), 'invoices_export.csv')
      toast.push('Export started', 'success')
    } catch (err: any) {
      toast.push(err.detail || err.message || 'Export failed', 'error')
    }
  }

  const totalPages = total ? Math.max(1, Math.ceil(total / size)) : page

  return (
    <div className="section" aria-busy={loading}>
      <h2>Invoices</h2>

      <div className="toolbar">
        <label className="field-group">
          <span>Search invoices</span>
          <input
            aria-label="Search invoices"
            placeholder="Search by number or customer"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>

        <label className="field-group">
          <span>Status</span>
          <select value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}>
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="paid">Paid</option>
            <option value="overdue">Overdue</option>
            <option value="cancelled">Cancelled</option>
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
        <button type="button" onClick={exportSelected} disabled={selected.length === 0}>
          Export selected
        </button>
        <span className="badge">{selected.length} selected</span>
      </div>

      {error ? <div className="error-banner" role="alert">{error}</div> : null}

      <div className="table-wrapper">
        {loading ? (
          <Skeleton rows={Math.min(size, 6)} />
        ) : items.length === 0 ? (
          <div className="empty-state">No invoices found. Try changing your filters or search terms.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: 32 }}>
                  <input type="checkbox" aria-label="Select all invoices" checked={selected.length > 0 && selected.length === items.length} onChange={toggleSelectAll} />
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('invoice_number')}>
                    Invoice # {sortBy === 'invoice_number' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('customer_id')}>
                    Customer {sortBy === 'customer_id' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('total')}>
                    Total {sortBy === 'total' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('status')}>
                    Status {sortBy === 'status' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>
                  <button type="button" className="table-sort-button" onClick={() => toggleSort('due_date')}>
                    Due {sortBy === 'due_date' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
                  </button>
                </th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((invoice) => (
                <tr key={invoice.id}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Select invoice ${invoice.invoice_number || invoice.id}`}
                      checked={selected.includes(invoice.id)}
                      onChange={() => toggleSelect(invoice.id)}
                    />
                  </td>
                  <td>{invoice.invoice_number || invoice.id}</td>
                  <td>{invoice.customer_id || '-'}</td>
                  <td>{invoice.total ?? '-'}</td>
                  <td>{invoice.status || '-'}</td>
                  <td>{invoice.due_date || '-'}</td>
                  <td style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    <button type="button" onClick={() => downloadInvoice(invoice.id)}>
                      Preview
                    </button>
                    <button type="button" onClick={() => downloadInvoice(invoice.id)}>
                      Download
                    </button>
                    <button type="button" onClick={() => emailInvoice(invoice.id)}>
                      Email
                    </button>
                    {invoice.status !== 'paid' && (
                      <button type="button" onClick={() => markPaid(invoice.id)}>
                        Mark Paid
                      </button>
                    )}
                    {invoice.status !== 'cancelled' && (
                      <button type="button" onClick={() => cancelInvoice(invoice.id)}>
                        Cancel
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
        <span>{total} total invoices</span>
      </div>
    </div>
  )
}
