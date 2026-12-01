const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
const SEARCH_PREFERENCES_KEY = 'searchPreferences'

export async function api(path, options = {}) {
  const token = localStorage.getItem('token')
  const headers = { ...(options.body && !(options.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) }
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(`${API_URL}${path}`, { ...options, headers })
  if (response.status === 204) return null
  const payload = await response.json()
  if (!response.ok) {
    const error = new Error(payload.error?.message || 'Request failed')
    error.fieldErrors = payload.error?.fieldErrors || {}
    throw error
  }
  return payload.data
}

export function photoUrl(src) {
  if (!src?.startsWith('/api/v1/photos/')) return src
  return new URL(src, new URL(API_URL, window.location.origin)).href
}

export function saveSession(auth) {
  saveSearchPreferences({ ...readSearchPreferences(), checkIn: '', checkOut: '' })
  localStorage.setItem('token', auth.token)
  localStorage.setItem('user', JSON.stringify(auth.user))
}

export function clearSession() {
  saveSearchPreferences({ ...readSearchPreferences(), checkIn: '', checkOut: '' })
  localStorage.removeItem('token')
  localStorage.removeItem('user')
}

export function readSession() {
  try {
    return JSON.parse(localStorage.getItem('user'))
  } catch {
    return null
  }
}

export function saveSearchPreferences(preferences) {
  sessionStorage.setItem(SEARCH_PREFERENCES_KEY, JSON.stringify({
    checkIn: preferences.checkIn,
    checkOut: preferences.checkOut,
    guests: Number(preferences.guests) || 2,
  }))
}

export function readSearchPreferences() {
  try {
    const preferences = JSON.parse(sessionStorage.getItem(SEARCH_PREFERENCES_KEY))
    return {
      checkIn: preferences?.checkIn || '',
      checkOut: preferences?.checkOut || '',
      guests: Number(preferences?.guests) || 2,
    }
  } catch {
    return { checkIn: '', checkOut: '', guests: 2 }
  }
}
