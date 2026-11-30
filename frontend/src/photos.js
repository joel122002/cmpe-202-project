export const MAX_PHOTO_BYTES = 10 * 1024 * 1024

export function movePhoto(photos, index, direction) {
  const target = index + direction
  if (index < 0 || index >= photos.length || target < 0 || target >= photos.length) return photos
  const reordered = [...photos]
  ;[reordered[index], reordered[target]] = [reordered[target], reordered[index]]
  return reordered
}

export function carouselIndex(index, count) {
  return count ? ((index % count) + count) % count : 0
}
