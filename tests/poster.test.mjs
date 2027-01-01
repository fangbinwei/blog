import { test } from 'node:test'
import assert from 'node:assert/strict'
import { loadPoster } from '../.vitepress/theme/poster.mjs'
import { posterImage } from '../.vitepress/theme/scenes.mjs'

function fixture(t) {
  const requests = [],
    paints = []
  const dataset = { scene: 'summit', sky: 'night', season: 'winter', poster: 'waiting' }
  class Picture {
    complete = true
    result = Promise.withResolvers()
    decode() {
      requests.push(this)
      return this.result.promise
    }
    getAttribute(name) {
      return this[name]
    }
  }
  const url = posterImage('night', 'summit', 'winter', false)
  const view = new EventTarget()
  const first = (view.__solaPoster = Object.assign(new Picture(), { src: url }))
  t.mock.timers.enable({ apis: ['setTimeout'] })
  for (const [name, value] of Object.entries({
    Image: Picture,
    window: view,
    document: { documentElement: { dataset } },
    navigator: { onLine: true },
    matchMedia: () => ({ matches: false })
  })) {
    const original = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { configurable: true, value })
    t.after(() => {
      if (original) Object.defineProperty(globalThis, name, original)
      else delete globalThis[name]
    })
  }
  const cancel = loadPoster(({ image }) => paints.push(image))
  assert.equal(requests[0], first)
  return { requests, paints, cancel, url, view }
}

test('retry is bounded, falls back to the smaller plate and resumes on reconnect', async (t) => {
  const { requests, paints, url, view } = fixture(t)
  for (const delay of [500, 1250, 60000]) {
    requests.at(-1).result.reject(new Error('failed'))
    await Promise.resolve()
    t.mock.timers.tick(delay)
  }
  assert.deepEqual(
    requests.map((r) => r.src),
    [url, url + '&retry=1', '/compact' + url]
  )
  assert.equal(paints.length, 0)
  view.dispatchEvent(new Event('online'))
  assert.equal(requests.length, 4)
  requests[3].result.resolve()
  await Promise.resolve()
  view.dispatchEvent(new Event('online'))
  assert.deepEqual(paints, [requests[3]])
  assert.equal(requests.length, 4)
})

test('a late decode cannot replace the current scene after timeout or cancellation', async (t) => {
  const { requests, paints, cancel } = fixture(t)
  t.mock.timers.tick(12000)
  t.mock.timers.tick(500)
  assert.equal(requests.length, 2)
  requests[0].result.resolve()
  await Promise.resolve()
  cancel()
  requests[1].result.resolve()
  await Promise.resolve()
  assert.equal(paints.length, 0)
})
