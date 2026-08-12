import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function AdminUsersRoles(){
  const [users, setUsers] = useState<any[]>([])
  const [roles, setRoles] = useState<any[]>([])

  useEffect(()=>{ (async ()=>{ try{ const u = await get('/api/v1/admin/users'); setUsers(u.items || u || []) }catch(e){ setUsers([]) } try{ const r = await get('/api/v1/admin/roles'); setRoles(r.items || r || []) }catch(e){ setRoles([]) } })() }, [])

  async function assignRole(userId:string, roleId:string){
    try{ await post(`/api/v1/admin/users/${userId}/roles`, { role_id: roleId }); alert('Assigned') }catch(e){ alert('Assign failed') }
  }

  return (
    <div id="admin-users" style={{ padding: 24 }}>
      <h3>Admin — Users & Roles</h3>
      <div style={{ display:'flex', gap:12 }}>
        <div style={{ flex:1 }}>
          <h4>Users</h4>
          <table style={{ width:'100%' }}>
            <thead><tr><th>Email</th><th>Active</th><th>Actions</th></tr></thead>
            <tbody>
              {users.map(u=> (
                <tr key={u.id}><td>{u.email}</td><td>{u.is_active ? 'Yes' : 'No'}</td><td>{roles.length>0 && <select onChange={e=> assignRole(u.id, e.target.value)}><option value="">Assign role</option>{roles.map(r=> <option key={r.id} value={r.id}>{r.name}</option>)}</select>}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <div style={{ width: 320 }}>
          <h4>Roles</h4>
          <ul>{roles.map(r=> <li key={r.id}>{r.name} - {r.description}</li>)}</ul>
        </div>
      </div>
    </div>
  )
}
