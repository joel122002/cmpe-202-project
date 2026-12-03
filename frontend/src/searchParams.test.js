import assert from 'node:assert/strict'
import test from 'node:test'
import { areaRadius, buildSearchParams, searchOrigin } from './searchParams.js'

const base = { checkIn: '2027-03-01', checkOut: '2027-03-03', guests: 2, arrivalTime: '', radiusMiles: 25, address: null, city: null, state: null, zipCode: null }
const locations = [{ city: 'San Jose', state: 'CA', zipCodes: ['95113'] }]
const params = form => Object.fromEntries(buildSearchParams({ ...base, ...form }, locations))

test('a chosen address searches around its coordinates with the selected radius', () => {
  const address = { label: '1 Main St', cityName: 'San Jose', stateCode: 'CA', zipCode: '95113', latitude: 37.33, longitude: -121.89 }
  assert.deepEqual(params({ address, radiusMiles: 10 }), { checkIn: '2027-03-01', checkOut: '2027-03-03', guests: '2', latitude: '37.33', longitude: '-121.89', radiusMiles: '10' })
})

test('a ZIP code from Google suggestions searches nearby, even if no listing uses that ZIP', () => {
  const zipCode = { label: '95112, San Jose, CA', zipCode: '95112', latitude: 37.35, longitude: -121.88 }
  assert.equal(params({ zipCode }).latitude, '37.35')
  assert.equal(params({ zipCode }).zipCode, undefined)
  assert.deepEqual(searchOrigin({ ...base, zipCode }), { latitude: 37.35, longitude: -121.88, label: '95112, San Jose, CA' })
})

test('a typed 5-digit ZIP falls back to an exact match; other text is rejected', () => {
  assert.equal(params({ zipCode: { label: '95113' } }).zipCode, '95113')
  assert.throws(() => params({ zipCode: { label: '951' } }), /5-digit ZIP/)
  assert.throws(() => params({ address: { label: 'somewhere' } }), /Choose an address/)
})

test('state-only address and city/state selects keep their filters', () => {
  assert.deepEqual(params({ address: { label: 'California, USA', stateCode: 'CA', stateName: 'California', latitude: 36, longitude: -119 } }).state, 'CA')
  assert.equal(params({ address: { label: 'California, USA', stateCode: 'CA', latitude: 36, longitude: -119 } }).latitude, undefined)
  const filters = params({ city: { value: 'San Jose' }, state: { value: 'CA' }, arrivalTime: '15:00' })
  assert.deepEqual([filters.city, filters.state, filters.arrivalTime, filters.latitude], ['San Jose', 'CA', '15:00', undefined])
})

test('map area radius covers the visible corner and stays within API limits', () => {
  assert.equal(areaRadius({ latitude: 37.33, longitude: -121.89 }, { latitude: 37.43, longitude: -121.79 }), 9)
  assert.equal(areaRadius({ latitude: 37, longitude: -121 }, { latitude: 37, longitude: -121 }), 1)
  assert.equal(areaRadius({ latitude: 37, longitude: -121 }, { latitude: 47, longitude: -101 }), 100)
})
