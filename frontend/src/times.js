// Formats a 24-hour "HH:MM" value from the API as "3:00 PM".
export function formatClock(value) {
  const [hours, minutes] = value.split(':').map(Number)
  return `${hours % 12 || 12}:${String(minutes).padStart(2, '0')} ${hours < 12 ? 'AM' : 'PM'}`
}
