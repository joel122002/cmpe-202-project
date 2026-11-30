import assert from 'node:assert/strict'
import test from 'node:test'
import { bookingCategory, filterBookings } from './bookings.js'

test('host bookings separate completed and cancelled stays and sort upcoming nearest first', () => {
  const stay = (id, checkIn, checkOut, status = 'CONFIRMED') => ({ id, checkIn, checkOut, status })
  const bookings = [
    stay('later', '2026-12-20', '2026-12-25'), stay('past', '2026-11-01', '2026-11-03'),
    stay('next', '2026-12-04', '2026-12-06'), stay('checkout', '2026-12-01', '2026-12-02'),
    stay('current', '2026-12-01', '2026-12-03'), stay('cancelled', '2026-12-05', '2026-12-06', 'CANCELLED'),
  ]
  assert.deepEqual(filterBookings(bookings, 'upcoming', '2026-12-02', true).map(b => b.id), ['current', 'next', 'later'])
  assert.deepEqual(filterBookings(bookings, 'past', '2026-12-02', true).map(b => b.id), ['checkout', 'past'])
  assert.equal(bookingCategory(bookings[5], '2026-12-02'), 'cancelled')
  assert.equal(bookings[0].id, 'later')
})
