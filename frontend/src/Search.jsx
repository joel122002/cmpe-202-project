import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Select from 'react-select'
import AddressAutocomplete from './AddressAutocomplete'
import { searchAddressFields, searchZipFields } from './address'
import StayScene from './StayScene'
import { amenityPreview } from './amenities'
import { api, readSearchPreferences, saveSearchPreferences } from './api'
import { buildSearchParams, RADIUS_OPTIONS, searchOrigin } from './searchParams'
import SearchMap from './SearchMap'
import { Message, price, PhotoCarousel } from './Ui'

export default function SearchPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState(() => ({ ...readSearchPreferences(), address: null, city: null, state: null, zipCode: null, arrivalTime: '', radiusMiles: 25 }))
  const [searchedOrigin, setSearchedOrigin] = useState(null)
  const [searchedRadius, setSearchedRadius] = useState(25)
  const [selectedId, setSelectedId] = useState(null)
  const [hoveredId, setHoveredId] = useState(null)
  const [locations, setLocations] = useState([])
  const [results, setResults] = useState([])
  const [searched, setSearched] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    api('/search/locations', { signal: controller.signal }).then(setLocations).catch(err => {
      if (!controller.signal.aborted) setError(err.message)
    })
    return () => controller.abort()
  }, [])
  useEffect(() => { saveSearchPreferences(form) }, [form.checkIn, form.checkOut, form.guests])
  const cityOptions = [...new Set(locations.map(location => location.city))].map(city => ({ value: city, label: city }))
  const stateOptions = [...new Set(locations.map(location => location.state))].map(state => ({ value: state, label: state }))

  function selectAddress(address) {
    setForm(current => ({ ...current, ...searchAddressFields(address, locations) }))
  }

  function selectCity(city) {
    const states = [...new Set(locations.filter(location => location.city === city?.value).map(location => location.state))]
    setForm(current => ({ ...current, address: null, city, state: states.length === 1 ? { value: states[0], label: states[0] } : null, zipCode: null }))
  }

  function selectState(state) {
    setForm(current => ({ ...current, address: null, city: null, state, zipCode: null }))
  }

  const selectMenuProps = {
    menuPortalTarget: typeof document === 'undefined' ? undefined : document.body,
    menuPosition: 'fixed',
    styles: { menuPortal: base => ({ ...base, zIndex: 20 }) },
  }

  async function runSearch(current) {
    setBusy(true)
    setError('')
    try {
      const params = buildSearchParams(current, locations)
      const rows = await api(`/search/listings?${params}`)
      setResults(rows)
      setSearchedOrigin(searchOrigin(current))
      setSearchedRadius(current.radiusMiles)
      setSelectedId(null)
      setSearched(true)
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  function search(event) {
    event.preventDefault()
    runSearch(form)
  }

  function changeRadius(event) {
    const next = { ...form, radiusMiles: Number(event.target.value) }
    setForm(next)
    runSearch(next)
  }

  // "Search this area" from the map: the visible area becomes the search location.
  function searchArea({ latitude, longitude, radiusMiles }) {
    const radius = RADIUS_OPTIONS.find(option => option >= radiusMiles) ?? RADIUS_OPTIONS.at(-1)
    const next = { ...form, address: { label: 'Map area', latitude, longitude }, city: null, state: null, zipCode: null, radiusMiles: radius }
    setForm(next)
    runSearch(next)
  }

  function selectFromMap(id) {
    setSelectedId(id)
    if (id) document.getElementById(`stay-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }

  return <div className="landing-page">
    <section className="landing-search" id="stay-search" aria-labelledby="search-title">
      <div className="search-section-heading"><h1 id="search-title">Find your next stay.</h1><span className="search-step">Choose your place, dates, and people.</span></div>
      <form className="search-card landing-search-form" onSubmit={search}>
        <div className="search-location search-address"><label htmlFor="search-address">Address</label><AddressAutocomplete value={form.address} onChange={selectAddress} /></div>
        <div className="search-location"><label htmlFor="search-city">City</label><Select {...selectMenuProps} inputId="search-city" className="location-select" classNamePrefix="location" options={cityOptions} value={form.city} onChange={selectCity} isClearable isSearchable placeholder="Any city" /></div>
        <div className="search-location"><label htmlFor="search-state">State</label><Select {...selectMenuProps} inputId="search-state" className="location-select" classNamePrefix="location" options={stateOptions} value={form.state} onChange={selectState} isClearable isSearchable placeholder="Any state" /></div>
        <div className="search-location"><label htmlFor="search-zip">ZIP code</label><AddressAutocomplete id="search-zip" value={form.zipCode} placeTypes={['postal_code']} placeholder="Any ZIP" unavailableText="ZIP suggestions are unavailable; type a 5-digit ZIP." onChange={zipCode => setForm(current => ({ ...current, ...searchZipFields(zipCode.label ? zipCode : null, locations) }))} /></div>
        <label className="search-date" htmlFor="check-in">Check-in<input id="check-in" type="date" value={form.checkIn} onChange={e => setForm({ ...form, checkIn: e.target.value })} required /></label>
        <label className="search-date" htmlFor="check-out">Check-out<input id="check-out" type="date" min={form.checkIn || undefined} value={form.checkOut} onChange={e => setForm({ ...form, checkOut: e.target.value })} required /></label>
        <label className="search-time" htmlFor="search-time">Arrival time<input id="search-time" type="time" value={form.arrivalTime} onChange={e => setForm({ ...form, arrivalTime: e.target.value })} title="Optional. Shows homes you can check in to by this time." /></label>
        <label className="search-guests" htmlFor="search-guests">Your group<input id="search-guests" type="number" size="2" min="1" value={form.guests} onChange={e => setForm({ ...form, guests: e.target.value })} required /></label>
        <button className="primary search-submit" disabled={busy}><span className="search-submit-label">{busy ? 'Finding your stay…' : 'Explore stays'}</span><span aria-hidden="true">↗</span></button>
      </form>
      <Message error={error} />
    </section>

    {!searched && <section className="landing-hero" aria-labelledby="landing-title">
      <div className="landing-copy">
        <h2 id="landing-title">New scenery.<br /><span>Same feeling<br className="desktop-break" /> of home.</span></h2>
        <p className="landing-intro">A weekend away. A slower morning. Find a place that fits your people, your plans, and your pace.</p>
      </div>
      <StayScene />
    </section>}

    {searched && <section className="landing-results" aria-labelledby="results-title" aria-busy={busy}>
      <div className="results-header"><div><p className="eyebrow">Find your kind of somewhere</p><h2 id="results-title">Good places. Better days.</h2></div><div className="results-tools">{searchedOrigin && <label className="radius-select">Within<select value={form.radiusMiles} onChange={changeRadius} disabled={busy}>{RADIUS_OPTIONS.map(miles => <option key={miles} value={miles}>{miles} miles</option>)}</select></label>}<span className="results-count" role="status">{busy ? 'Looking for your next stay…' : `${results.length} ${results.length === 1 ? 'stay' : 'stays'} found`}</span></div></div>
      <div className="results-layout">
        <div className="results-list">
          {results.length > 0 ? <div className="grid landing-listings">
            {results.map((listing, index) => <article id={`stay-${listing.id}`} className={`listing-card${selectedId === listing.id ? ' is-selected' : ''}`} style={{ '--card-order': Math.min(index, 5) }} key={listing.id} onMouseEnter={() => setHoveredId(listing.id)} onMouseLeave={() => setHoveredId(null)}>
              <div className="stay-card-media"><PhotoCarousel photos={listing.photoUrls} name={listing.name} href={`/listings/${listing.id}`} /><span className="stay-card-rating">{listing.reviewCount ? `★ ${listing.averageRating.toFixed(1)} · ${listing.reviewCount}` : 'No reviews yet'}</span></div>
              <Link className="listing-card-content" to={`/listings/${listing.id}`}><p className="stay-card-location">{listing.city}, {listing.state}{listing.distanceMiles != null && ` · ${listing.distanceMiles} mi away`}</p><h3>{listing.name}</h3>{listing.amenities.length > 0 && (({ shown, hidden }) => <ul className="amenity-chips" aria-label="Amenities">{shown.map(amenity => <li key={amenity}>{amenity}</li>)}{hidden > 0 && <li>+{hidden} more</li>}</ul>)(amenityPreview(listing.amenities))}<div className="stay-card-footer"><span><strong>{price(listing.pricePerNightCents)}</strong> / night</span><span>{listing.maxGuests} guests</span></div></Link>
            </article>)}
          </div> : <div className="discovery-empty">
            <div className="discovery-mark" aria-hidden="true">⌕</div>
            <div><h3>Somewhere else is calling.</h3><p>No homes match this search. Try different dates, a wider radius, or move the map and search this area.</p></div>
            <a href="#stay-search" aria-label="Back to stay search">Try another search <span aria-hidden="true">↗</span></a>
          </div>}
        </div>
        <aside className="results-map" aria-label="Results map">
          <SearchMap results={results} origin={searchedOrigin} radiusMiles={searchedRadius} selectedId={selectedId} hoveredId={hoveredId} onSelect={selectFromMap} onOpen={id => navigate(`/listings/${id}`)} onSearchArea={searchArea} />
        </aside>
      </div>
    </section>}

    <div className="stay-promises" aria-label="Booking essentials">
      <div><span aria-hidden="true">⌂</span><p><strong>A place of your own</strong><small>Browse admin-approved rentals.</small></p></div>
      <div><span aria-hidden="true">☀</span><p><strong>A little time away</strong><small>Plan a stay of up to 14 nights.</small></p></div>
      <div><span aria-hidden="true">↗</span><p><strong>Space for your people</strong><small>Find a home that fits your group.</small></p></div>
    </div>

    <footer className="landing-footer"><span className="brand">Stay Simple</span><p>A different place. A familiar feeling.</p><a href="#stay-search">Back to top ↑</a></footer>
  </div>
}
