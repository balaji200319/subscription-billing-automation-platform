const BASE = '' // same-origin proxy to backend
const MAX_NETWORK_RETRIES = 2

function wait(ms: number){
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function parseBody(response: Response){
  const ct = response.headers.get('content-type') || ''
  if (ct.includes('application/json')) {
    return response.json()
  }
  return null
}

async function refreshTokens(){
  const refreshToken = localStorage.getItem('refresh_token')
  if (!refreshToken) {
    throw { detail: 'Refresh token missing' }
  }

  const response = await fetch(BASE + '/api/v1/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken })
  })

  const payload = await parseBody(response)
  if (!response.ok) {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    throw payload || { detail: 'Token refresh failed' }
  }

  if (payload?.access_token) {
    localStorage.setItem('access_token', payload.access_token)
  }
  if (payload?.refresh_token) {
    localStorage.setItem('refresh_token', payload.refresh_token)
  }

  return payload
}

async function request(path: string, opts: RequestInit = {}, authenticated = true, retries = 0){
  const headers: Record<string,string> = opts.headers ? (opts.headers as Record<string,string>) : {}
  const token = localStorage.getItem('access_token')
  if (authenticated && token) {
    headers['Authorization'] = 'Bearer ' + token
  }

  if (opts.body && !(opts.body instanceof FormData) && typeof opts.body !== 'string' && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  const requestInit: RequestInit = { ...opts, headers }

  try {
    const res = await fetch(BASE + path, requestInit)

    if (res.status === 401 && authenticated && retries === 0) {
      try {
        await refreshTokens()
        return request(path, opts, authenticated, retries + 1)
      } catch (refreshError) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        throw refreshError
      }
    }

    if (res.status === 204) return null
    const ct = res.headers.get('content-type') || ''
    if (ct.includes('application/json')) {
      const json = await res.json()
      if (!res.ok) throw json
      return json
    }

    if (res.ok) return res
    const text = await res.text()
    throw { detail: text }
  } catch (error: any) {
    if (retries < MAX_NETWORK_RETRIES && (error instanceof TypeError || error?.message?.includes('NetworkError'))) {
      await wait(200 * (retries + 1))
      return request(path, opts, authenticated, retries + 1)
    }
    throw error
  }
}

const getCache = new Map<string, { expires: number; data: any }>()
const CACHE_TTL = 30_000

export async function get(path: string){
  const cacheKey = path
  const cached = getCache.get(cacheKey)
  if (cached && cached.expires > Date.now()) {
    return cached.data
  }

  const data = await request(path, { method: 'GET' })
  if (!(data instanceof Response)) {
    getCache.set(cacheKey, { expires: Date.now() + CACHE_TTL, data })
  }
  return data
}

export async function post(path: string, body: any){
  const opts: RequestInit = { method: 'POST' }
  if (body instanceof FormData){
    opts.body = body
  } else {
    opts.headers = { 'Content-Type': 'application/json' }
    opts.body = JSON.stringify(body)
  }
  return request(path, opts)
}
export async function put(path: string, body: any){
  return request(path, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
}
export async function del(path: string){
  return request(path, { method: 'DELETE' })
}

export async function download(path: string, filename: string, opts: RequestInit = {}){
  const response = await request(path, { method: opts.method || 'GET', ...opts }, true)
  if (!(response instanceof Response)) {
    throw new Error('Download failed')
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
