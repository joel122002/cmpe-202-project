export function addressFromPlace(place, fallbackLabel = '') {
  const components = place.addressComponents || []
  const component = type => components.find(item => item.types.includes(type))
  const city = component('locality') || component('postal_town') || component('sublocality_level_1')
  const state = component('administrative_area_level_1')
  const unit = component('subpremise')?.longText
  return {
    label: place.formattedAddress || fallbackLabel,
    streetAddress: [component('street_number')?.longText, component('route')?.longText, unit ? `#${unit}` : ''].filter(Boolean).join(' '),
    cityName: city?.longText,
    stateCode: state?.shortText,
    stateName: state?.longText,
    zipCode: [component('postal_code')?.longText, component('postal_code_suffix')?.longText].filter(Boolean).join('-'),
    latitude: place.location?.lat(),
    longitude: place.location?.lng(),
  }
}

export function listingAddressFields(address) {
  if (address.streetAddress === undefined) {
    return { address: address.label, latitude: '', longitude: '' }
  }
  return {
    address: address.streetAddress,
    city: address.cityName || '',
    state: address.stateCode || '',
    zipCode: address.zipCode || '',
    latitude: address.latitude ?? '',
    longitude: address.longitude ?? '',
  }
}

const option = value => value ? { value, label: value } : null

export function searchAddressFields(address, locations) {
  const state = locations.find(item => [address?.stateCode?.toLowerCase(), address?.stateName?.toLowerCase()].includes(item.state.toLowerCase()))?.state || address?.stateCode || address?.stateName
  const city = locations.find(item => item.city.toLowerCase() === address?.cityName?.toLowerCase() && item.state === state)?.city || address?.cityName
  const zip = address?.zipCode?.split('-')[0]
  return { address, city: option(city), state: option(state), zipCode: zip ? { label: zip } : null }
}

// Picking a ZIP code (from Google or typed) replaces the address; known city/state are shown for context.
export function searchZipFields(zipCode, locations) {
  if (!zipCode) return { address: null, zipCode: null, city: null, state: null }
  const { city, state } = searchAddressFields(zipCode, locations)
  return { address: null, zipCode, city: zipCode.cityName ? city : null, state: zipCode.stateCode ? state : null }
}
