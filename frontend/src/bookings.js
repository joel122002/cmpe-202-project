export function bookingCategory(booking, today) {
  return booking.status === 'CANCELLED' ? 'cancelled' : booking.checkOut <= today ? 'past' : 'upcoming'
}

export function filterBookings(bookings, filter, today, host) {
  const filtered = bookings.filter(booking => filter === 'all' || bookingCategory(booking, today) === filter)
  return host ? filtered.sort((a, b) => filter === 'past' ? b.checkOut.localeCompare(a.checkOut) : a.checkIn.localeCompare(b.checkIn)) : filtered
}
