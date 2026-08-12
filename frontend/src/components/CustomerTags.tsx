import React, { useState, useEffect } from 'react'
import { post, del } from '../api'

export default function CustomerTags({ customerId, initial = [] as any[], onChanged }: { customerId: string, initial?: any[], onChanged?: ()=>void }){
  const [tags, setTags] = useState(initial)
  const [name, setName] = useState('')

  useEffect(()=>{ setTags(initial) }, [initial])

  async function add(){
    if(!name) return
    try{
      const t = await post(`/api/v1/customers/${customerId}/tags`, { name })
      setTags([...tags, t])
      setName('')
      onChanged && onChanged()
    }catch(err:any){ alert(err.detail || JSON.stringify(err)) }
  }

  async function remove(id: string){
    try{
      await del(`/api/v1/customers/${customerId}/tags/${id}`)
      setTags(tags.filter(t=> t.id !== id))
      onChanged && onChanged()
    }catch(err:any){ alert(err.detail || JSON.stringify(err)) }
  }

  return (
    <div>
      <h4>Tags</h4>
      <div>
        <input value={name} onChange={e=>setName(e.target.value)} />
        <button onClick={add}>Add</button>
      </div>
      <ul>
        {tags.map(t=> <li key={t.id}>{t.name} <button onClick={()=>remove(t.id)}>x</button></li>)}
      </ul>
    </div>
  )
}
