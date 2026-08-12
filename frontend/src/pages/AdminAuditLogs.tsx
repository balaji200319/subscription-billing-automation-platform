import React, { useEffect, useState } from 'react'
import { get } from '../api'

export default function AdminAuditLogs(){
  const [items, setItems] = useState<any[]>([])
  useEffect(()=>{ (async ()=>{ try{ const d = await get('/api/v1/admin/audit-logs'); setItems(d.items || d || []) }catch(e){ setItems([]) } })() }, [])
  return (
    <div id="admin-audit" style={{ padding: 24 }}>
      <h3>Admin — Audit Logs</h3>
      <div style={{ maxHeight: 400, overflow: 'auto' }}>
        <ul>
          {items.map(a=> <li key={a.id}>{a.created_at} — {a.actor_id || a.actor} — {a.action} — {a.detail}</li>)}
        </ul>
      </div>
    </div>
  )
}
