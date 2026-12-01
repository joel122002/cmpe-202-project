import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'

test('login and logout clear stored dates while preserving guest count', async t => {
  const original = { localStorage: globalThis.localStorage, sessionStorage: globalThis.sessionStorage }
  t.after(() => Object.assign(globalThis, original))
  const storage = () => {
    const values = new Map()
    return { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value), removeItem: key => values.delete(key) }
  }
  globalThis.localStorage = storage()
  globalThis.sessionStorage = storage()
  const source = (await readFile(new URL('./api.js', import.meta.url), 'utf8')).replaceAll('import.meta.env', '({})')
  const { saveSession, clearSession, saveSearchPreferences, readSearchPreferences, readSession } = await import(`data:text/javascript,${encodeURIComponent(source)}`)
  const preferences = { checkIn: '2026-12-10', checkOut: '2026-12-12', guests: 4 }
  saveSearchPreferences(preferences)
  saveSession({ token: 'token', user: { id: 'customer' } })
  assert.deepEqual(readSearchPreferences(), { checkIn: '', checkOut: '', guests: 4 })
  assert.equal(readSession().id, 'customer')
  saveSearchPreferences(preferences)
  clearSession()
  assert.deepEqual(readSearchPreferences(), { checkIn: '', checkOut: '', guests: 4 })
  assert.equal(readSession(), null)
  assert.equal(localStorage.getItem('token'), null)
})
