import { test } from 'node:test'
import assert from 'node:assert/strict'
import { runInNewContext } from 'node:vm'
import { readFileSync, existsSync } from 'node:fs'
import { sceneBoot } from '../.vitepress/sceneBoot.mjs'
import {
  sceneIds,
  sceneImage,
  motionSheet,
  scenes,
  intervals,
  sceneKey,
  skyKey,
  resolveScene,
  resolveSky
} from '../.vitepress/theme/scenes.mjs'

test('the propeller and mill frames fit the shipped transparent WebP', () => {
  const { width, height, url } = motionSheet
  const sheet = readFileSync(new URL('../content/public' + url, import.meta.url))
  assert.equal(sheet.toString('ascii', 8, 16), 'WEBPVP8X')
  assert.ok(sheet[20] & 0x10, 'The cloud layer must show between blades')
  assert.equal(sheet.readUIntLE(24, 3) + 1, width)
  assert.equal(sheet.readUIntLE(27, 3) + 1, height)
  // A 16-column propeller strip next to six columns of stacked mill pairs.
  assert.equal(width, 16 * 84 + 6 * 100)
  assert.equal(height, ((2 * 96) / 16) * 144)
  assert.ok(((2 * 24) / 6) * (100 + 76) <= height)
})

test('panoramas, WebGL and inner-page landscapes share assets and sun positions', () => {
  const theme = new URL('../.vitepress/theme/', import.meta.url)
  const styles = readFileSync(new URL('style.css', theme), 'utf8')
  const atmosphere = readFileSync(new URL('atmosphere.css', theme), 'utf8')
  for (const { id, orbit } of scenes) {
    const selector = id === 'summit' ? ':root {' : `:root[data-scene='${id}'] {`
    const palette = atmosphere.split(selector)[1]?.split('}')[0] || ''
    assert.ok(palette.includes(`--sun-x: ${orbit[0] * 100}%`), id)
    assert.ok(palette.includes(`--sun-y: ${orbit[1] * 100}%`), id)
    for (const phase of ['day', 'night']) {
      const url = sceneImage(phase, id)
      assert.ok(styles.includes(`--${phase}-art: url('${url}')`), url)
      for (const asset of [url, sceneImage(phase, id, true)])
        assert.ok(existsSync(new URL('../content/public' + asset, import.meta.url)), asset)
    }
  }
})

function boot(search, storage, time = Date.now(), pathname = '/') {
  const root = {
    dataset: {},
    classList: {
      toggle(_, on) {
        root.dark = on
      }
    }
  }
  runInNewContext(sceneBoot, {
    URLSearchParams,
    Date: class extends Date {
      constructor(value = time) {
        super(value)
      }
    },
    location: { search, pathname },
    localStorage: storage,
    document: { documentElement: root }
  })
  return root
}

test('listening scenes can be shared without replacing or renewing a home selection', () => {
  const now = Date.now()
  const saved = JSON.stringify({ id: 'summit', hours: 6, until: now + 60000 })
  const writes = []
  const storage = {
    getItem: (k) => (k === sceneKey ? saved : null),
    setItem: (k) => writes.push(k)
  }
  assert.equal(boot('', storage, now, '/listen/').dataset.scene, 'headland')
  assert.equal(boot('?scene=rail', storage, now, '/listen/').dataset.scene, 'rail')
  assert.equal(boot('', storage, now).dataset.scene, 'summit')
  assert.deepEqual(writes, [])
})

test('random choices last a full interval and never immediately repeat', () => {
  const choose = (saved, time) => resolveScene(sceneIds, intervals, saved, null, time, () => 0)
  const first = choose(null, 1234)
  assert.equal(first.hours, 24)
  assert.equal(first.until, 1234 + 86400000)
  for (const hours of intervals) {
    const record = { id: first.id, hours, until: hours * 3600000 }
    const raw = JSON.stringify(record)
    assert.deepEqual(choose(raw, record.until - 1), record)
    const next = choose(raw, record.until)
    assert.notEqual(next.id, record.id)
    assert.equal(next.hours, hours)
    assert.equal(next.until, 2 * record.until)
  }
})

test('boot selects once, preserves fixed IDs and ignores malformed or expired settings', () => {
  const values = new Map()
  const storage = { getItem: (k) => values.get(k), setItem: (k, v) => values.set(k, v) }
  const first = boot('', storage).dataset.scene
  assert.ok(sceneIds.includes(first))
  assert.equal(boot('', storage).dataset.scene, first)
  for (const invalid of ['undefined', 'unknown', 'null', '{"hours":10,"id":"bogus"}']) {
    values.set(sceneKey, invalid)
    assert.ok(sceneIds.includes(boot('', storage).dataset.scene))
    assert.equal(JSON.parse(values.get(sceneKey)).hours, 24)
  }
  values.set(sceneKey, 'air')
  for (const id of sceneIds) {
    assert.equal(boot('?scene=' + id, storage).dataset.scene, id)
    assert.equal(values.get(sceneKey), 'air')
  }
  assert.equal(boot('?scene=unknown', storage).dataset.scene, 'air')
  const blocked = {
    getItem() {
      throw Error()
    },
    setItem() {
      throw Error()
    }
  }
  const session = boot('', blocked).dataset
  assert.equal(JSON.parse(session.sessionScene).id, session.scene)
  assert.equal(boot('?scene=summit', blocked).dataset.scene, 'summit')
  for (const mode of ['dark', 'light']) {
    values.set(skyKey, mode)
    assert.equal(boot('', storage).dark, mode === 'dark')
  }
})

const local = (day, hour, minute = 0) => new Date(2026, 11, day, hour, minute)

test('only an explicit lock persists through local dawn and dusk', () => {
  for (const hour of [0, 5, 6, 12, 17, 18, 23]) {
    const now = local(27, hour)
    for (const value of [null, 'clock', 'dark@bogus', 'light@Infinity', '']) {
      const sky = resolveSky(value, now)
      assert.equal(sky.night, hour < 6 || hour >= 18)
      assert.ok(sky.auto && !sky.temporary)
    }
    for (const value of ['fixed-light', 'fixed-dark']) {
      const sky = resolveSky(value, now)
      assert.equal(sky.night, value === 'fixed-dark')
      assert.ok(!sky.auto && !sky.temporary)
      assert.equal(sky.until, Infinity)
    }
  }
})

test('a temporary choice survives reload and midnight but never the next boundary', () => {
  for (const [when, choice, until] of [
    [local(27, 2), 'light', local(27, 6)],
    [local(27, 6), 'dark', local(27, 18)],
    [local(27, 17, 59), 'dark', local(27, 18)],
    [local(27, 18), 'light', local(28, 6)]
  ]) {
    const override = resolveSky(choice, when)
    assert.ok(override.auto && override.temporary)
    assert.equal(override.night, choice === 'dark')
    assert.equal(override.until, until.getTime())
    assert.deepEqual(resolveSky(override.value, new Date(+until - 1)), override)
    assert.equal(resolveSky(override.value, until).value, 'clock')
    assert.equal(resolveSky(override.night ? 'light' : 'dark', when).value, 'clock')
    const nextDay = local(28, when.getHours())
    assert.deepEqual(resolveSky(override.value, nextDay), resolveSky('clock', nextDay))
  }
})

test('first paint dates old preferences once and retires them after a sleeping tab wakes', () => {
  const values = new Map([
    [skyKey, 'light'],
    [sceneKey, 'rail']
  ])
  const storage = { getItem: (k) => values.get(k), setItem: (k, v) => values.set(k, v) }
  assert.equal(boot('', storage, local(27, 23)).dark, false)
  const saved = values.get(skyKey)
  assert.equal(saved, 'light@' + local(28, 6).getTime())
  assert.equal(boot('', storage, local(28, 3)).dark, false)
  assert.equal(values.get(skyKey), saved)
  assert.equal(boot('', storage, local(28, 19)).dark, true)
  assert.equal(values.get(skyKey), 'clock')
  assert.equal(values.get(sceneKey), 'rail')
  values.set(skyKey, 'fixed-light')
  assert.equal(boot('', storage, local(28, 19)).dark, false)
  assert.equal(values.get(skyKey), 'fixed-light')
})
