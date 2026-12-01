// Must match the Amenity values accepted by backend/app/schemas.py.
export const AMENITIES = [
  'Wi-Fi', 'Kitchen', 'Free parking', 'Air conditioning', 'Heating', 'Washer', 'Dryer', 'TV',
  'Dedicated workspace', 'Pool', 'Hot tub', 'Pet friendly', 'EV charger', 'Self check-in',
]

export function toggleAmenity(selected, amenity) {
  return selected.includes(amenity) ? selected.filter(item => item !== amenity) : AMENITIES.filter(item => item === amenity || selected.includes(item))
}

export function amenityPreview(amenities, limit = 3) {
  return { shown: amenities.slice(0, limit), hidden: Math.max(0, amenities.length - limit) }
}
