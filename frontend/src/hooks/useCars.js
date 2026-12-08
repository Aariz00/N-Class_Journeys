import { useEffect, useState } from 'react'
import { api } from '../lib/api.js'

export function useCars(slug) {
  const [state, setState] = useState({ cars: [], car: null, loading: true, error: false, errorMessage: '' })

  useEffect(() => {
    const controller = new AbortController()
    setState({ cars: [], car: null, loading: true, error: false, errorMessage: '' })

    const request = slug
      ? api.get(`/cars/${encodeURIComponent(slug)}`, { signal: controller.signal })
      : api.get('/cars', { signal: controller.signal })

    request.then(({ data }) => {
      const payload = data?.data ?? data
      setState({
        cars: Array.isArray(payload) ? payload : (payload?.cars ?? []),
        car: slug ? (payload?.car ?? payload) : null,
        loading: false,
        error: false,
        errorMessage: '',
      })
    }).catch((error) => {
      if (error.name !== 'CanceledError' && error.name !== 'AbortError') {
        const errorMessage = error.response?.status === 404
          ? 'The live vehicle catalogue is not connected yet. Listings will appear here once inventory is available.'
          : 'The vehicle catalogue could not load just now. Please try again shortly.'
        setState({ cars: [], car: null, loading: false, error: true, errorMessage })
      }
    })

    return () => controller.abort()
  }, [slug])

  return state
}
