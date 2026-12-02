import assert from 'node:assert/strict'
import test from 'node:test'
import { formatClock } from './times.js'

test('clock times display in 12-hour format', () => {
  assert.equal(formatClock('00:00'), '12:00 AM')
  assert.equal(formatClock('09:05'), '9:05 AM')
  assert.equal(formatClock('12:30'), '12:30 PM')
  assert.equal(formatClock('15:00'), '3:00 PM')
  assert.equal(formatClock('23:59'), '11:59 PM')
})
