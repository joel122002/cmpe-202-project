import assert from 'node:assert/strict'
import test from 'node:test'
import { addressFromPlace, listingAddressFields, searchAddressFields, searchZipFields } from './address.js'

const part = (type, longText, shortText = longText) => ({ types: [type], longText, shortText })

const locations = [{ city: 'Boston', state: 'MA', zipCodes: ['02108'] }, { city: 'Austin', state: 'TX', zipCodes: ['78701'] }]

test('address search populates ZIP and normalizes ZIP+4 for the listing catalog', () => {
  const address = { label: '10 Main Street', cityName: 'boston', stateCode: 'MA', zipCode: '02108-1234' }
  assert.deepEqual(searchAddressFields(address, locations), {
    address, city: { value: 'Boston', label: 'Boston' }, state: { value: 'MA', label: 'MA' }, zipCode: { label: '02108' },
  })
  assert.equal(searchAddressFields({ label: 'Boston' }, locations).zipCode, null)
})

test('ZIP-first search fills city/state, clears autocomplete and handles clearing ZIP', () => {
  const zipCode = { label: '02108, Boston, MA, USA', cityName: 'Boston', stateCode: 'MA', zipCode: '02108', latitude: 42.36, longitude: -71.06 }
  assert.deepEqual(searchZipFields(zipCode, locations), {
    address: null, zipCode, city: { value: 'Boston', label: 'Boston' }, state: { value: 'MA', label: 'MA' },
  })
  assert.deepEqual(searchZipFields({ label: '02108' }, locations), { address: null, zipCode: { label: '02108' }, city: null, state: null })
  assert.deepEqual(searchZipFields(null, locations), { address: null, zipCode: null, city: null, state: null })
})

test('selected Google address fills separate host address fields and coordinates', () => {
  const address = addressFromPlace({
    formattedAddress: '10 Main Street, Boston, MA 02108-1234, USA',
    addressComponents: [
      part('street_number', '10'), part('route', 'Main Street'), part('locality', 'Boston'),
      part('administrative_area_level_1', 'Massachusetts', 'MA'),
      part('postal_code', '02108'), part('postal_code_suffix', '1234'),
    ],
    location: { lat: () => 42.36, lng: () => -71.06 },
  })
  assert.equal(address.label, '10 Main Street, Boston, MA 02108-1234, USA')
  assert.equal(address.stateName, 'Massachusetts')
  assert.deepEqual(listingAddressFields(address), {
    address: '10 Main Street', city: 'Boston', state: 'MA', zipCode: '02108-1234',
    latitude: 42.36, longitude: -71.06,
  })
})

test('preserves apartment numbers and prefers locality over borough or postal town', () => {
  const address = addressFromPlace({ addressComponents: [
    part('street_number', '20'), part('route', 'Broadway'), part('subpremise', '4B'),
    part('sublocality_level_1', 'Manhattan'), part('postal_town', 'Postal town'), part('locality', 'New York'),
  ] })
  assert.equal(address.streetAddress, '20 Broadway #4B')
  assert.equal(address.cityName, 'New York')
  assert.equal(addressFromPlace({ addressComponents: [part('postal_town', 'Town')] }).cityName, 'Town')
  assert.equal(addressFromPlace({ addressComponents: [part('sublocality_level_1', 'Brooklyn')] }).cityName, 'Brooklyn')
})

test('incomplete selections clear previous location fields instead of keeping stale values', () => {
  const existing = { address: 'Old Street', city: 'Austin', state: 'TX', zipCode: '78701', latitude: 30, longitude: -97 }
  const selected = addressFromPlace({ addressComponents: [part('route', 'New Street')] }, 'New Street')
  assert.equal(selected.label, 'New Street')
  assert.deepEqual({ ...existing, ...listingAddressFields(selected) }, {
    address: 'New Street', city: '', state: '', zipCode: '', latitude: '', longitude: '',
  })
  assert.equal(listingAddressFields(addressFromPlace({})).address, '')
})

test('manual street edits preserve city/state/ZIP but discard old coordinates', () => {
  const existing = { address: 'Old Street', city: 'Austin', state: 'TX', zipCode: '78701', latitude: 30, longitude: -97 }
  assert.deepEqual({ ...existing, ...listingAddressFields({ label: '12 Oak Road', latitude: null, longitude: null }) }, {
    address: '12 Oak Road', city: 'Austin', state: 'TX', zipCode: '78701', latitude: '', longitude: '',
  })
  assert.equal(listingAddressFields({ streetAddress: 'Equator Road', latitude: 0, longitude: 0 }).latitude, 0)
})
