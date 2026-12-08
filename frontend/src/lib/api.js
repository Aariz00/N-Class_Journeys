import axios from 'axios'

let csrfToken = ''

export function setCsrfToken(token) {
  csrfToken = typeof token === 'string' ? token : ''
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api',
  headers: { Accept: 'application/json' },
  timeout: 15000,
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  if (!['get', 'head', 'options'].includes((config.method || 'get').toLowerCase()) && csrfToken) config.headers['X-CSRF-TOKEN'] = csrfToken
  return config
})
