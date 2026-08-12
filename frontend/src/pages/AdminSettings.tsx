import React, { useEffect, useState } from 'react'
import { get, post } from '../api'

export default function AdminSettings(){
  const [settings, setSettings] = useState<any>({})
  useEffect(()=>{ (async ()=>{ try{ const s = await get('/api/v1/admin/settings'); setSettings(s || {}) }catch(e){ setSettings({}) } })() }, [])

  async function save(){
    try{ await post('/api/v1/admin/settings', settings); alert('Saved') }catch(e){ alert('Save failed') }
  }

  return (
    <div id="settings" style={{ padding: 24 }}>
      <h3>Admin — System Settings</h3>
      <div>
        <label>Company Name</label>
        <input value={settings.company_name || ''} onChange={e=> setSettings({...settings, company_name: e.target.value})} />
      </div>
      <div>
        <label>Default Currency</label>
        <input value={settings.currency || 'USD'} onChange={e=> setSettings({...settings, currency: e.target.value})} />
      </div>
      <div style={{ marginTop: 12 }}>
        <button onClick={save}>Save Settings</button>
      </div>
    </div>
  )
}
