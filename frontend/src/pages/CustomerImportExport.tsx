import React, { useState } from 'react'
import { post, get } from '../api'

export default function CustomerImportExport(){
  const [file, setFile] = useState<File | null>(null)
  const [msg, setMsg] = useState('')

  async function upload(e: React.FormEvent){
    e.preventDefault()
    if(!file) return setMsg('Choose a file')
    const fd = new FormData()
    fd.append('file', file)
    try{
      const res = await post('/api/v1/customers/bulk-import', fd)
      setMsg('Import result: ' + JSON.stringify(res))
    }catch(err:any){ setMsg(err.detail || JSON.stringify(err)) }
  }

  async function exportCsv(){
    const res = await get('/api/v1/customers/export.csv')
    if(res instanceof Response){
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'customers.csv'
      a.click()
    }
  }

  async function exportXlsx(){
    const res = await get('/api/v1/customers/export.xlsx')
    if(res instanceof Response){
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'customers.xlsx'
      a.click()
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Import / Export</h2>
      <form onSubmit={upload}>
        <input type="file" onChange={e=> setFile(e.target.files ? e.target.files[0] : null)} />
        <button type="submit">Upload CSV</button>
      </form>
      <div style={{ marginTop: 12 }}>
        <button onClick={exportCsv}>Export CSV</button>
        <button onClick={exportXlsx}>Export Excel</button>
      </div>
      <p>{msg}</p>
    </div>
  )
}
