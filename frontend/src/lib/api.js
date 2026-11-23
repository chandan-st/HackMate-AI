import axios from 'axios'

const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export const api = axios.create({ baseURL: `${BASE}/api` })

api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem('hm_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401 && !err.config.url.startsWith('/auth/')) {
      localStorage.removeItem('hm_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  },
)

export function errMsg(err) {
  const d = err?.response?.data?.detail
  if (Array.isArray(d)) return d.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join(', ')
  return d || err?.message || 'Something went wrong'
}

export function wsUrl(path) {
  const token = localStorage.getItem('hm_token') || ''
  const origin = BASE || window.location.origin
  return `${origin.replace(/^http/, 'ws')}/api${path}?token=${encodeURIComponent(token)}`
}
