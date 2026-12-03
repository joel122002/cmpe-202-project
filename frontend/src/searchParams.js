import { distanceMiles } from './geo.js'

export const RADIUS_OPTIONS = [5, 10, 25, 50, 100]

// The point a proximity search is centred on: a chosen address, a chosen ZIP code, or a map area.
export function searchOrigin(form) {
  for (const place of [form.address, form.zipCode]) {
    if (place?.latitude != null && place.longitude != null && !(place.stateCode && !place.cityName && !place.zipCode)) {
      return { latitude: place.latitude, longitude: place.longitude, label: place.label }
    }
  }
  return null
}

export function buildSearchParams(form, locations) {
  const params = new URLSearchParams({ checkIn: form.checkIn, checkOut: form.checkOut, guests: form.guests })
  if (form.arrivalTime) params.set('arrivalTime', form.arrivalTime)
  const address = form.address
  // A whole state picked in the address box searches that state rather than a point.
  if (address?.stateCode && !address.cityName && !address.zipCode) {
    const catalogState = locations.find(({ state }) => state.toLowerCase() === address.stateCode.toLowerCase())
      ?? locations.find(({ state }) => state.toLowerCase() === address.stateName?.toLowerCase())
    params.set('state', catalogState?.state ?? address.stateCode)
    return params
  }
  const origin = searchOrigin(form)
  if (origin) {
    params.set('latitude', origin.latitude)
    params.set('longitude', origin.longitude)
    params.set('radiusMiles', form.radiusMiles)
    return params
  }
  if (address?.label?.trim()) throw new Error('Choose an address or state from the suggestions, or clear the Address field.')
  const zip = form.zipCode?.label?.trim()
  if (zip) {
    // Without Google suggestions, a typed 5-digit ZIP still matches listings exactly.
    if (!/^\d{5}$/.test(zip)) throw new Error('Choose a ZIP code from the suggestions, or enter a 5-digit ZIP code.')
    params.set('zipCode', zip)
  }
  if (form.city) params.set('city', form.city.value)
  if (form.state) params.set('state', form.state.value)
  return params
}

// Radius that covers the visible map, so "Search this area" finds what the user is looking at.
export function areaRadius(center, corner) {
  const miles = distanceMiles(center.latitude, center.longitude, corner.latitude, corner.longitude)
  return Math.min(100, Math.max(1, Math.ceil(miles)))
}
