import assert from 'node:assert/strict'
import test from 'node:test'
import { AMENITIES, amenityPreview, toggleAmenity } from './amenities.js'

test('toggling amenities adds in catalog order and removes selected items', () => {
  assert.deepEqual(toggleAmenity([], 'Pool'), ['Pool'])
  assert.deepEqual(toggleAmenity(['Pool'], 'Wi-Fi'), ['Wi-Fi', 'Pool'])
  assert.deepEqual(toggleAmenity(['Wi-Fi', 'Pool'], 'Wi-Fi'), ['Pool'])
  assert.equal(new Set(AMENITIES).size, AMENITIES.length)
})

test('amenity preview shows the first items and counts the rest', () => {
  assert.deepEqual(amenityPreview(['Wi-Fi', 'Kitchen', 'TV', 'Pool', 'Washer']), { shown: ['Wi-Fi', 'Kitchen', 'TV'], hidden: 2 })
  assert.deepEqual(amenityPreview(['Wi-Fi']), { shown: ['Wi-Fi'], hidden: 0 })
  assert.deepEqual(amenityPreview([]), { shown: [], hidden: 0 })
})
