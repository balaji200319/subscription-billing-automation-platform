import React from 'react'

export default React.memo(function Skeleton({ rows = 4 }: { rows?: number }){
  const items = Array.from({ length: rows })
  return (
    <div aria-hidden>
      {items.map((_, i)=> (
        <div key={i} style={{ display: 'flex', gap: 8, marginBottom: 8, alignItems: 'center' }}>
          <div style={{ width: 40, height: 24, background: '#e5e7eb', borderRadius: 4 }} />
          <div style={{ flex: 1 }}>
            <div style={{ height: 12, background: '#e5e7eb', borderRadius: 4, width: '60%', marginBottom: 6 }} />
            <div style={{ height: 10, background: '#f3f4f6', borderRadius: 4, width: '30%' }} />
          </div>
        </div>
      ))}
    </div>
  )
})
