import { useEffect, useRef, useState } from 'react'
import { photoUrl } from './api'
import { importMapsLibrary, MAP_ID } from './maps'
import { areaRadius } from './searchParams'
import { price } from './Ui'

const US_CENTER = { lat: 39.5, lng: -98.35 }

function pinClass(selected, hovered) {
  return `map-price-pin${selected ? ' is-selected' : ''}${hovered ? ' is-hovered' : ''}`
}

// Interactive results map: a price pin per home, the search centre and radius, and "Search this area".
export default function SearchMap({ results, origin, radiusMiles, selectedId, hoveredId, onSelect, onOpen, onSearchArea }) {
  const container = useRef(null)
  const map = useRef(null)
  const libraries = useRef(null)
  const markers = useRef(new Map())
  const overlays = useRef([])
  const infoWindow = useRef(null)
  const programmaticMove = useRef(false)
  const onSelectRef = useRef(onSelect)
  onSelectRef.current = onSelect
  const onOpenRef = useRef(onOpen)
  onOpenRef.current = onOpen
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const [moved, setMoved] = useState(false)

  useEffect(() => {
    let active = true
    Promise.all([importMapsLibrary('maps'), importMapsLibrary('marker')]).then(([maps, marker]) => {
      if (!active) return
      libraries.current = { maps, marker }
      map.current = new maps.Map(container.current, {
        center: US_CENTER, zoom: 4, mapId: MAP_ID,
        clickableIcons: false, fullscreenControl: false, streetViewControl: false, mapTypeControl: false,
      })
      infoWindow.current = new maps.InfoWindow()
      infoWindow.current.addListener('closeclick', () => onSelectRef.current(null))
      // Offer "Search this area" only after the user drags or zooms, not when we fit the view or open a preview.
      map.current.addListener('dragend', () => setMoved(true))
      map.current.addListener('zoom_changed', () => { if (!programmaticMove.current) setMoved(true) })
      map.current.addListener('idle', () => { programmaticMove.current = false })
      setReady(true)
    }).catch(err => {
      console.error('Google Maps failed to load.', err)
      if (active) setError('The map is unavailable. Results are still listed.')
    })
    return () => { active = false }
  }, [])

  // Rebuild pins whenever the results change, then fit the view to them.
  useEffect(() => {
    if (!ready) return
    const { maps, marker } = libraries.current
    markers.current.forEach(pin => { pin.map = null })
    markers.current.clear()
    overlays.current.forEach(overlay => overlay.setMap ? overlay.setMap(null) : (overlay.map = null))
    overlays.current = []
    infoWindow.current.close()
    const bounds = new window.google.maps.LatLngBounds()
    for (const listing of results) {
      if (listing.latitude == null || listing.longitude == null) continue
      const content = document.createElement('button')
      content.type = 'button'
      content.className = pinClass(false, false)
      content.textContent = price(listing.pricePerNightCents).replace(/\.00$/, '')
      content.setAttribute('aria-label', `${listing.name}, ${price(listing.pricePerNightCents)} per night`)
      const position = { lat: listing.latitude, lng: listing.longitude }
      const pin = new marker.AdvancedMarkerElement({ map: map.current, position, content, title: listing.name, gmpClickable: true })
      pin.addListener('click', () => onSelectRef.current(listing.id))
      markers.current.set(listing.id, pin)
      bounds.extend(position)
    }
    if (origin) {
      const center = { lat: origin.latitude, lng: origin.longitude }
      const dot = document.createElement('span')
      dot.className = 'map-origin-dot'
      overlays.current.push(new marker.AdvancedMarkerElement({ map: map.current, position: center, content: dot, title: origin.label || 'Search location', zIndex: 0 }))
      overlays.current.push(new maps.Circle({
        map: map.current, center, radius: radiusMiles * 1609.34, clickable: false,
        strokeColor: '#1f6b52', strokeOpacity: 0.5, strokeWeight: 1, fillColor: '#1f6b52', fillOpacity: 0.06,
      }))
      if (!results.length) bounds.union(overlays.current[1].getBounds())
      bounds.extend(center)
    }
    programmaticMove.current = true
    setMoved(false)
    if (bounds.isEmpty()) {
      map.current.setCenter(US_CENTER)
      map.current.setZoom(4)
    } else if (results.length === 1 && !origin) {
      map.current.setCenter(bounds.getCenter())
      map.current.setZoom(12)
    } else map.current.fitBounds(bounds, 48)
  }, [ready, results, origin, radiusMiles])

  // Highlight the selected/hovered pin and show a preview card for the selected home.
  useEffect(() => {
    if (!ready) return
    markers.current.forEach((pin, id) => {
      pin.content.className = pinClass(id === selectedId, id === hoveredId)
      pin.zIndex = id === selectedId || id === hoveredId ? 1000 : null
    })
    const listing = results.find(item => item.id === selectedId)
    const pin = markers.current.get(selectedId)
    if (!listing || !pin) { infoWindow.current.close(); return }
    const card = document.createElement('a')
    card.className = 'map-preview'
    card.href = `/listings/${listing.id}`
    const photo = listing.photoUrls[0]
    card.innerHTML = `${photo ? '<img alt="" />' : ''}<strong></strong><span></span><small></small>`
    if (photo) card.querySelector('img').src = photoUrl(photo)
    card.querySelector('strong').textContent = listing.name
    card.querySelector('span').textContent = `${price(listing.pricePerNightCents)} / night · ${listing.reviewCount ? `★ ${listing.averageRating.toFixed(1)}` : 'New'}`
    card.querySelector('small').textContent = listing.distanceMiles != null ? `${listing.distanceMiles} mi away · ${listing.city}, ${listing.state}` : `${listing.city}, ${listing.state}`
    card.addEventListener('click', event => {
      event.preventDefault()
      onOpenRef.current(listing.id)
    })
    infoWindow.current.setContent(card)
    infoWindow.current.open({ map: map.current, anchor: pin, shouldFocus: false })
  }, [ready, results, selectedId, hoveredId])

  function searchArea() {
    const bounds = map.current.getBounds()
    if (!bounds) return
    const center = bounds.getCenter()
    const corner = bounds.getNorthEast()
    setMoved(false)
    onSearchArea({
      latitude: center.lat(), longitude: center.lng(),
      radiusMiles: areaRadius({ latitude: center.lat(), longitude: center.lng() }, { latitude: corner.lat(), longitude: corner.lng() }),
    })
  }

  return <div className="search-map">
    <div ref={container} className="search-map-canvas" role="region" aria-label="Map of search results" />
    {error && <div className="search-map-fallback"><span aria-hidden="true">⌖</span><p>{error}</p></div>}
    {ready && moved && <button type="button" className="search-map-area primary" onClick={searchArea}>Search this area</button>}
  </div>
}
