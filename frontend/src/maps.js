const API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY
// Advanced markers need a map ID; Google's DEMO_MAP_ID works for development and demos.
export const MAP_ID = import.meta.env.VITE_GOOGLE_MAPS_MAP_ID || 'DEMO_MAP_ID'

let sdkPromise

function loadSdk() {
  if (!API_KEY) return Promise.reject(new Error('Google Maps is not configured.'))
  if (typeof window.google?.maps?.importLibrary === 'function') return Promise.resolve()
  sdkPromise ||= new Promise((resolve, reject) => {
    const script = document.createElement('script')
    const callback = 'staySimpleMapsReady'
    function finish(error) {
      window.clearTimeout(timeout)
      delete window[callback]
      if (error) {
        script.remove()
        sdkPromise = null
        reject(error)
      } else resolve()
    }
    const timeout = window.setTimeout(() => finish(new Error('Google Maps did not signal readiness. Check the browser console for Google Maps API errors.')), 15000)
    window[callback] = () => finish()
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(API_KEY)}&v=weekly&loading=async&callback=${callback}`
    script.async = true
    script.onerror = () => finish(new Error('Google Maps script failed to load.'))
    document.head.appendChild(script)
  })
  return sdkPromise
}

export async function importMapsLibrary(name) {
  await loadSdk()
  return window.google.maps.importLibrary(name)
}
