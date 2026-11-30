import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import { carouselIndex, movePhoto } from './photos.js'

test('photo moves preserve every photo and never mutate the saved order', () => {
  const photos = ['first', 'second', 'third', 'fourth']
  const moved = movePhoto(photos, 2, -1)
  assert.deepEqual(moved, ['first', 'third', 'second', 'fourth'])
  assert.deepEqual(movePhoto(moved, 1, 1), photos)
  assert.deepEqual(photos, ['first', 'second', 'third', 'fourth'])
  assert.equal(movePhoto(photos, 0, -1), photos)
  assert.equal(movePhoto(photos, 3, 1), photos)
  assert.deepEqual(movePhoto([], 0, 1), [])
})

test('carousel visits every photo in saved order and wraps in either direction', () => {
  const photos = ['cover', 'kitchen', 'bedroom', 'bathroom', 'garden', 'balcony', 'view']
  const visited = []
  let index = 0
  for (let step = 0; step < photos.length; step++) {
    visited.push(photos[index])
    index = carouselIndex(index + 1, photos.length)
  }
  assert.deepEqual(visited, photos)
  assert.equal(index, 0)
  assert.equal(carouselIndex(-1, photos.length), photos.length - 1)
  assert.equal(carouselIndex(1, 1), 0)
  assert.equal(carouselIndex(1, 0), 0)
})

test('uploads let fetch set multipart boundaries and resolve stored photo paths to the API', async t => {
  const original = { fetch: globalThis.fetch, localStorage: globalThis.localStorage, window: globalThis.window }
  t.after(() => Object.assign(globalThis, original))
  globalThis.localStorage = { getItem: () => 'host-token' }
  globalThis.window = { location: { origin: 'http://localhost:5173' } }
  let request
  globalThis.fetch = async (url, options) => {
    request = { url, options }
    return { status: 201, ok: true, json: async () => ({ data: { url: '/api/v1/photos/host/photo.jpg' } }) }
  }
  const source = (await readFile(new URL('./api.js', import.meta.url), 'utf8')).replaceAll('import.meta.env', "({ VITE_API_URL: 'http://localhost:8000/api/v1' })")
  const { api, photoUrl } = await import(`data:text/javascript,${encodeURIComponent(source)}`)
  const body = new FormData()
  body.append('photo', new Blob(['image'], { type: 'image/jpeg' }), 'photo.jpg')
  await api('/hosts/me/photos', { method: 'POST', body })
  assert.equal(request.options.body, body)
  assert.equal(request.options.headers.Authorization, 'Bearer host-token')
  assert.equal(request.options.headers['Content-Type'], undefined)
  assert.equal(photoUrl('/api/v1/photos/host/photo.jpg'), 'http://localhost:8000/api/v1/photos/host/photo.jpg')
  assert.equal(photoUrl('https://example.com/photo.jpg'), 'https://example.com/photo.jpg')
  await api('/listings', { method: 'POST', body: JSON.stringify({ photoUrls: [] }) })
  assert.equal(request.options.headers['Content-Type'], 'application/json')
})
