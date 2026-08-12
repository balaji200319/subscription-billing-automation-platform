import React, { useState } from 'react'
import { post, get } from '../api'

export default function CustomerDocuments({ customerId, onUploaded }: { customerId: string, onUploaded?: ()=>void }){
  const [file, setFile] = useState<File | null>(null)
  const [msg, setMsg] = useState('')
  const [docs, setDocs] = useState<any[]>([])

  async function load(){
    const d = await get(`/api/v1/customers/${customerId}/documents`)
    setDocs(d)
  }

  async function upload(e: React.FormEvent){
    e.preventDefault()
    if(!file) return setMsg('Select file')
    const fd = new FormData()
    fd.append('file', file)
    try{
      await post(`/api/v1/customers/${customerId}/documents`, fd)
      setMsg('Uploaded')
      setFile(null)
      onUploaded && onUploaded()
      load()
    }catch(err:any){ setMsg(err.detail || JSON.stringify(err)) }
  }

  return (
    <div>
      <h4>Documents</h4>
      <form onSubmit={upload}>
        <input type="file" onChange={e=> setFile(e.target.files ? e.target.files[0] : null)} />
        <button type="submit">Upload</button>
      </form>
      <p>{msg}</p>
      <ul>
        {docs.map(d=> <li key={d.id}><a href={'/uploads/' + d.path} target="_blank" rel="noreferrer">{d.filename}</a></li>)}
      </ul>
    </div>
  )
}
