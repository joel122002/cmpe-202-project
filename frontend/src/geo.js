export function distanceMiles(latitude, longitude, otherLatitude, otherLongitude) {
  const radians = degrees => degrees * Math.PI / 180
  const latitudeDelta = radians(otherLatitude - latitude)
  const longitudeDelta = radians(otherLongitude - longitude)
  const value = Math.sin(latitudeDelta / 2) ** 2 + Math.cos(radians(latitude)) * Math.cos(radians(otherLatitude)) * Math.sin(longitudeDelta / 2) ** 2
  return 2 * 3958.8 * Math.asin(Math.sqrt(value))
}
