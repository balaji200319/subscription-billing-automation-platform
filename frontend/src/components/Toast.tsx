import React, { createContext, useContext, useState, useCallback } from 'react'

type Toast = { id: number; message: string; type?: 'info' | 'success' | 'error' }

type ToastContextValue = {
  push: (message: string, type?: Toast['type']) => void
  remove: (id: number) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

export function useToast(){
  const context = useContext(ToastContext)
  if (!context) throw new Error('useToast must be used within ToastProvider')
  return context
}

const ToastItem = React.memo(function ToastItem({ toast, remove }: { toast: Toast; remove: (id: number) => void }){
  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        minWidth: 220,
        padding: 14,
        borderRadius: 16,
        background: toast.type === 'error' ? '#dc2626' : toast.type === 'success' ? '#16a34a' : '#2563eb',
        color: '#fff',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.16)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
        <span>{toast.message}</span>
        <button
          type="button"
          onClick={() => remove(toast.id)}
          aria-label="Dismiss notification"
          style={{ background: 'transparent', border: 'none', color: '#fff', cursor: 'pointer', fontSize: '1rem' }}
        >
          ✕
        </button>
      </div>
    </div>
  )
})

export function ToastProvider({ children }: { children: React.ReactNode }){
  const [toasts, setToasts] = useState<Toast[]>([])
  const push = useCallback((message: string, type: Toast['type'] = 'info') => {
    const id = Date.now() + Math.floor(Math.random() * 1000)
    setToasts((current) => [...current, { id, message, type }])
    setTimeout(() => setToasts((current) => current.filter((toast) => toast.id !== id)), 5000)
  }, [])
  const remove = useCallback((id: number) => setToasts((current) => current.filter((toast) => toast.id !== id)), [])

  return (
    <ToastContext.Provider value={{ push, remove }}>
      {children}
      <div aria-live="polite" aria-atomic="true" style={{ position: 'fixed', right: 12, top: 12, zIndex: 9999, display: 'flex', flexDirection: 'column', gap: 8 }}>
        {toasts.map((toast) => (
          <ToastItem key={toast.id} toast={toast} remove={remove} />
        ))}
      </div>
    </ToastContext.Provider>
  )
}
