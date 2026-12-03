import { useEffect, useRef, useState } from 'react'
import { addressFromPlace } from './address'
import { importMapsLibrary } from './maps'

let placesPromise

function loadPlaces() {
  placesPromise ||= importMapsLibrary('places').then(places => {
    if (!places.AutocompleteSuggestion || !places.AutocompleteSessionToken) throw new Error('Google Maps loaded without the Places Autocomplete Data API.')
    return places
  }).catch(error => {
    placesPromise = null
    throw error
  })
  return placesPromise
}

export default function AddressAutocomplete({ value, onChange, id = 'search-address', placeholder = 'Any address', required = false, placeTypes, unavailableText = 'Address suggestions are unavailable.' }) {
  const [suggestions, setSuggestions] = useState([])
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const placesRef = useRef(null)
  const sessionTokenRef = useRef(null)
  const requestRef = useRef(0)
  const onChangeRef = useRef(onChange)
  onChangeRef.current = onChange

  useEffect(() => {
    if (value === null) {
      ++requestRef.current
      setSuggestions([])
      sessionTokenRef.current = null
    }
  }, [value])

  useEffect(() => {
    let active = true
    loadPlaces().then(places => {
      if (active) {
        placesRef.current = places
        setReady(true)
      }
    }).catch(error => {
      if (active) {
        console.error('Google Maps address autocomplete failed to load.', error)
        setError(unavailableText)
      }
    })
    return () => { active = false; ++requestRef.current }
  }, [])

  async function search(event) {
    const input = event.target.value
    const requestId = ++requestRef.current
    setSuggestions([])
    if (ready) setError('')
    onChangeRef.current({ label: input, latitude: null, longitude: null })
    if (!ready || input.trim().length < 2) return
    const { AutocompleteSuggestion, AutocompleteSessionToken } = placesRef.current
    sessionTokenRef.current ||= new AutocompleteSessionToken()
    try {
      const { suggestions } = await AutocompleteSuggestion.fetchAutocompleteSuggestions({
        input,
        includedRegionCodes: ['us'],
        ...(placeTypes ? { includedPrimaryTypes: placeTypes } : {}),
        sessionToken: sessionTokenRef.current,
      })
      if (requestId === requestRef.current) setSuggestions(suggestions.map(item => item.placePrediction).filter(Boolean))
    } catch (error) {
      if (requestId === requestRef.current) setError(unavailableText)
      console.error('Google Maps address suggestions failed.', error)
    }
  }

  async function select(prediction) {
    const requestId = ++requestRef.current
    sessionTokenRef.current = null
    setSuggestions([])
    try {
      const place = prediction.toPlace()
      await place.fetchFields({ fields: ['addressComponents', 'formattedAddress', 'location'] })
      if (requestId !== requestRef.current) return
      const address = addressFromPlace(place, prediction.text?.toString() || '')
      if (!address.stateCode && !place.location) throw new Error('Selected place has no location.')
      setError('')
      onChangeRef.current(address)
    } catch (error) {
      if (requestId === requestRef.current) setError('Could not retrieve that address. Please try again.')
      console.error('Google Maps address selection failed.', error)
    }
  }

  return <div className="address-autocomplete">
    <input id={id} type="text" value={value?.label || ''} onChange={search} placeholder={placeholder} required={required} autoComplete="off" role="combobox" aria-expanded={suggestions.length > 0} aria-autocomplete="list" aria-controls={`${id}-suggestions`} aria-describedby={error ? `${id}-error` : undefined} onKeyDown={event => {
      if (event.key === 'Escape') { ++requestRef.current; setSuggestions([]) }
      if (event.key === 'Enter' && suggestions.length > 0) { event.preventDefault(); select(suggestions[0]) }
    }} />
    {error && <small id={`${id}-error`} role="status">{error}</small>}
    {suggestions.length > 0 && <ul id={`${id}-suggestions`} className="address-suggestions" role="listbox">
      {suggestions.map(prediction => <li key={prediction.placeId} role="option">
        <button type="button" onMouseDown={event => event.preventDefault()} onClick={() => select(prediction)}>
          <span className="suggestion-title">{prediction.mainText?.toString() || prediction.text?.toString()}</span>
          <small>{prediction.secondaryText?.toString()}</small>
        </button>
      </li>)}
    </ul>}
  </div>
}
