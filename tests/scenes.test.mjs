import { test } from 'node:test'
import assert from 'node:assert/strict'
import { runInNewContext } from 'node:vm'
import { readFileSync } from 'node:fs'
import { primeHero, sceneBoot } from '../.vitepress/sceneBoot.mjs'
import {
  sceneIds,
  sceneImage,
  posterImage,
  airAsset,
  motionSheet,
  scenes,
  intervals,
  sceneKey,
  skyChoice,
  skyKey,
  tabSkyKey,
  seasonKey,
  seasonIds,
  resolveSeason,
  listeningHref,
  scenePreview,
  resolveScene,
  resolveSky
} from '../.vitepress/theme/scenes.mjs'

test('the airship animation sheets keep their frame layout in every season', () => {
  const { width, height, url } = motionSheet
  assert.equal(airAsset('motion', 'summer'), url)
  for (const name of ['motion', 'flags', 'layers']) {
    const paths = seasonIds.map(
      (season) => new URL(airAsset(name, season), import.meta.url).pathname
    )
    assert.equal(new Set(paths).size, seasonIds.length, name)
  }
  for (const season of seasonIds) {
    assert.deepEqual(dimensions(airAsset('motion', season), true), [width, height], season)
    assert.deepEqual(dimensions(airAsset('flags', season)), [160 * 6, 52 * 8], season)
    assert.deepEqual(dimensions(airAsset('layers', season)), [736, 656 * 3], season)
  }
  // A 16-column propeller strip next to six columns of stacked mill pairs.
  assert.equal(width, 16 * 84 + 6 * 100)
  assert.equal(height, ((2 * 96) / 16) * 144)
  assert.ok(((2 * 24) / 6) * (100 + 76) <= height)
})

function dimensions(path, transparent = false) {
  const data = readFileSync(new URL('../content/public' + path, import.meta.url))
  assert.equal(data.toString('ascii', 8, 12), 'WEBP', path)
  const format = data.toString('ascii', 12, 16)
  if (transparent) {
    assert.equal(format, 'VP8X', path)
    assert.ok(data[20] & 0x10, 'The cloud layer must show between blades in ' + path)
  }
  if (format === 'VP8X') return [data.readUIntLE(24, 3) + 1, data.readUIntLE(27, 3) + 1]
  assert.equal(format, 'VP8 ', path)
  return [data.readUInt16LE(26), data.readUInt16LE(28)]
}

test('panoramas, WebGL and inner-page landscapes share assets and sun positions', () => {
  const theme = new URL('../.vitepress/theme/', import.meta.url)
  const styles = readFileSync(new URL('style.css', theme), 'utf8')
  const seasons = readFileSync(new URL('seasons.css', theme), 'utf8')
  const atmosphere = readFileSync(new URL('atmosphere.css', theme), 'utf8')
  for (const { id, orbit } of scenes) {
    const selector = id === 'summit' ? ':root {' : `:root[data-scene='${id}'] {`
    const palette = atmosphere.split(selector)[1]?.split('}')[0] || ''
    assert.ok(palette.includes(`--sun-x: ${orbit[0] * 100}%`), id)
    assert.ok(palette.includes(`--sun-y: ${orbit[1] * 100}%`), id)
    const size = dimensions(sceneImage('day', id))
    assert.equal(size[0], 3 * size[1], id)
    for (const phase of ['day', 'dusk', 'night']) {
      const property = `--${phase}-${id}`
      assert.ok(styles.includes(`--${phase}-art: var(${property})`), property)
      for (const season of seasonIds) {
        const root = season === 'summer' ? ':root {' : `:root[data-season='${season}'] {`
        const rules = seasons.split(root)[1]?.split('}')[0] || ''
        const url = sceneImage(phase, id, false, season)
        assert.ok(rules.includes(`${property}: url('${url}')`), url)
        assert.deepEqual(dimensions(url), size, url)
        const thumbnail = sceneImage(phase, id, true, season)
        assert.deepEqual(dimensions(thumbnail), [480, 240], thumbnail)
      }
    }
  }
})

function boot(search, storage, time = Date.now(), pathname = '/', tab, timeZone = 'Asia/Shanghai') {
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
    Intl: { DateTimeFormat: () => ({ resolvedOptions: () => ({ timeZone }) }) },
    Date: class extends Date {
      static now() {
        return +time
      }
      constructor(value = time) {
        super(value)
      }
    },
    location: { search, pathname },
    localStorage: storage,
    sessionStorage: tab,
    document: { documentElement: root }
  })
  return root
}

test('the local calendar and hemisphere agree before and after hydration', () => {
  const north = [
    'winter',
    'winter',
    'spring',
    'spring',
    'spring',
    'summer',
    'summer',
    'summer',
    'autumn',
    'autumn',
    'autumn',
    'winter'
  ]
  for (const [month, expected] of north.entries()) {
    const now = new Date(2026, month, 1)
    for (const [zone, id] of [
      ['Asia/Shanghai', expected],
      ['Australia/Sydney', north[(month + 6) % 12]],
      ['America/Argentina/Buenos_Aires', north[(month + 6) % 12]]
    ]) {
      const season = resolveSeason(null, now, '', zone)
      assert.deepEqual(season, { id, current: id, auto: true, preview: false })
      assert.equal(boot('', undefined, now, '/', undefined, zone).dataset.season, id)
    }
  }
  const now = new Date(2026, 11, 1)
  assert.equal(resolveSeason('bad', now, '?season=unknown', '').id, 'winter')
  assert.equal(resolveSeason(null, new Date(+now - 1), '', 'Asia/Shanghai').id, 'autumn')
})

test('only the current tab can override the season and a preview never replaces it', () => {
  const now = new Date(2026, 11, 27)
  const writes = []
  const storage = {
    getItem: (key) => (key === seasonKey ? 'summer' : 'air'),
    setItem: (key) => writes.push(key)
  }
  const tab = {
    getItem: (key) => (key === seasonKey ? 'spring' : null),
    setItem: (key) => writes.push(key)
  }
  const blocked = {
    getItem() {
      throw Error('Storage unavailable')
    }
  }
  for (const path of ['/', '/listen/', '/notes/airship.html']) {
    assert.equal(boot('', storage, now, path).dataset.season, 'winter')
    assert.equal(boot('', blocked, now, path, blocked).dataset.season, 'winter')
    assert.equal(boot('?season=autumn', storage, now, path, tab).dataset.season, 'autumn')
    assert.equal(boot('?season=bad', storage, now, path, tab).dataset.season, 'spring')
    assert.equal(boot('', storage, now, path, tab).dataset.season, 'spring')
  }
  assert.deepEqual(writes, [])
})

test('listening scenes can be shared without replacing or renewing a home selection', () => {
  const now = Date.now()
  const saved = JSON.stringify({ id: 'summit', hours: 6, until: now + 60000 })
  const writes = []
  const storage = {
    getItem: (k) => (k === sceneKey ? saved : null),
    setItem: (k) => writes.push(k)
  }
  assert.equal(boot('', storage, now, '/listen/').dataset.scene, 'summit')
  assert.equal(boot('?scene=rail', storage, now, '/listen/').dataset.scene, 'rail')
  assert.equal(boot('', storage, now).dataset.scene, 'summit')
  assert.deepEqual(writes, [])
})

test('the music link carries only explicit previews and leaves the underlying schedule alone', () => {
  const now = new Date(2026, 11, 27, 12)
  const rotation = JSON.stringify({ id: 'rail', hours: 6, until: +now + 60000 })
  const temporary = resolveSky('dusk', now).value
  for (const stored of ['air', rotation]) {
    const home = stored === 'air' ? 'air' : 'rail'
    const writes = []
    const storage = {
      getItem: (key) => (key === sceneKey ? stored : null),
      setItem: (key) => writes.push(key)
    }
    const tab = {
      getItem: (key) => ({ [tabSkyKey]: temporary, [seasonKey]: 'summer' })[key],
      setItem: (key) => writes.push(key)
    }
    for (const [search, expected, id, phase, expectedSeason = 'summer'] of [
      ['', '', home, 'dusk'],
      ['?scene=no&sky=no&season=no', '', home, 'dusk'],
      ['?scene=summit&track=ignored', '?scene=summit', 'summit', 'dusk'],
      ['?sky=night&extra=ignored', '?sky=night', home, 'night'],
      ['?sky=day&scene=headland', '?scene=headland&sky=day', 'headland', 'day'],
      ['?season=spring', '?season=spring', home, 'dusk', 'spring'],
      [
        '?season=autumn&scene=rail&sky=day',
        '?scene=rail&sky=day&season=autumn',
        'rail',
        'day',
        'autumn'
      ]
    ]) {
      const scene = resolveScene(sceneIds, intervals, stored, scenePreview({ search }), +now)
      const sky = resolveSky(temporary, now, search)
      const season = resolveSeason(tab.getItem(seasonKey), now, search)
      const href = listeningHref(scene, sky, season)
      assert.equal(href, '/listen/' + expected)
      const url = new URL(href, 'https://blog.solaz.top')
      const root = boot(url.search, storage, +now, url.pathname, tab)
      assert.equal(root.dataset.scene, id)
      assert.equal(root.dataset.sky, phase)
      assert.equal(root.dataset.season, expectedSeason)
      assert.equal(root.dark, phase === 'night')
    }
    assert.deepEqual(writes, [])
  }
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
})

const local = (day, hour, minute = 0) => new Date(2026, 11, day, hour, minute)
const choices = { light: 'day', dusk: 'dusk', dark: 'night' }

test('automatic skies and first paint agree at all three local boundaries', () => {
  for (const [now, phase, until] of [
    [local(27, 0), 'night', local(27, 6)],
    [local(27, 5, 59), 'night', local(27, 6)],
    [local(27, 6), 'day', local(27, 17)],
    [local(27, 16, 59), 'day', local(27, 17)],
    [local(27, 17), 'dusk', local(27, 19)],
    [local(27, 18, 59), 'dusk', local(27, 19)],
    [local(27, 19), 'night', local(28, 6)],
    [local(27, 23, 59), 'night', local(28, 6)]
  ]) {
    for (const value of [null, 'clock', 'dark@bogus', 'light@Infinity', 'dusk@1', 'fixed-x', '']) {
      const sky = resolveSky(value, now)
      assert.equal(sky.phase, phase)
      assert.equal(sky.night, phase === 'night')
      assert.equal(sky.until, +until)
      assert.equal(sky.mode, 'clock')
    }
    assert.deepEqual(resolveSky(skyChoice('day', 'clock'), now), resolveSky(null, now))
    const root = boot('', undefined, now)
    assert.equal(root.dataset.sky, phase)
    assert.equal(root.dark, phase === 'night')
  }
})

test('a fixed choice persists across tabs and local time boundaries', () => {
  for (const now of [local(27, 6), local(27, 17), local(27, 19), local(28, 0)]) {
    for (const [choice, phase] of Object.entries(choices)) {
      const value = skyChoice(phase, 'fixed')
      assert.equal(value, 'fixed-' + choice)
      const sky = resolveSky(value, now)
      assert.equal(sky.phase, phase)
      assert.equal(sky.night, phase === 'night')
      assert.equal(sky.value, value)
      assert.equal(sky.mode, 'fixed')
      assert.equal(sky.until, Infinity)
      const root = boot('', { getItem: (k) => (k === skyKey ? value : 'rail') }, now)
      assert.equal(root.dataset.sky, phase)
      assert.equal(root.dark, phase === 'night')
    }
  }
})

test('a manual choice stays in this tab across all boundaries, even if it matches the clock', () => {
  const now = local(27, 20, 2)
  for (const [choice, phase] of Object.entries(choices)) {
    const manual = resolveSky(skyChoice(phase), now)
    assert.equal(manual.mode, 'tab')
    assert.equal(manual.until, Infinity)
    assert.deepEqual(resolveSky(choice, now), manual)
    const tab = { getItem: (key) => (key === tabSkyKey ? manual.value : null) }
    for (const hour of [0, 6, 17, 19]) {
      const later = local(28, hour)
      assert.equal(resolveSky(manual.value, later).phase, phase)
      assert.equal(boot('', undefined, later, '/listen/', tab).dataset.sky, phase)
    }
  }
})

test('only an explicit timer returns the tab to its local clock at the next boundary', () => {
  for (const [when, until] of [
    [local(27, 2), local(27, 6)],
    [local(27, 6), local(27, 17)],
    [local(27, 17), local(27, 19)],
    [local(27, 19), local(28, 6)]
  ]) {
    for (const phase of Object.values(choices)) {
      const override = resolveSky(skyChoice(phase, 'until'), when)
      assert.equal(override.mode, 'until')
      assert.equal(override.phase, phase)
      assert.equal(override.night, phase === 'night')
      assert.equal(override.until, +until)
      assert.deepEqual(resolveSky(override.value, new Date(+until - 1)), override)
      assert.deepEqual(resolveSky(override.value, until), resolveSky('clock', until))
      const nextDay = local(28, when.getHours())
      assert.deepEqual(resolveSky(override.value, nextDay), resolveSky('clock', nextDay))
    }
  }
})

test('legacy deadlines migrate only while active, without creating an opt-in timer', () => {
  const now = local(27, 20, 2)
  const boundary = local(28, 6)
  const old = 'dusk@' + Number(boundary)
  const tab = { getItem: (key) => (key === tabSkyKey ? old : null) }
  const migrated = resolveSky(old, now)
  assert.deepEqual(migrated, resolveSky(skyChoice('dusk'), now))
  assert.equal(boot('', undefined, now, '/', tab).dataset.sky, 'dusk')
  assert.equal(resolveSky(migrated.value, boundary).phase, 'dusk')
  assert.equal(resolveSky(old, boundary).mode, 'clock')
  assert.equal(boot('', undefined, boundary, '/', tab).dataset.sky, 'day')
})

test('a dusk preview leaves the saved sky and scene untouched', () => {
  const writes = []
  const storage = {
    getItem: (k) => (k === skyKey ? 'fixed-dark' : 'rail'),
    setItem: (k) => writes.push(k)
  }
  const now = local(27, 10)
  for (const pathname of ['/', '/listen/']) {
    const root = boot('?scene=air&sky=dusk', storage, now, pathname)
    assert.equal(root.dataset.scene, 'air')
    assert.equal(root.dataset.sky, 'dusk')
    assert.equal(root.dark, false)
  }
  assert.equal(boot('?sky=unknown', storage, now).dataset.sky, 'night')
  const restored = boot('', storage, now)
  assert.equal(restored.dataset.scene, 'rail')
  assert.equal(restored.dataset.sky, 'night')
  // Even an undated legacy choice must not be rewritten from a preview.
  storage.getItem = (k) => (k === skyKey ? 'dark' : 'rail')
  assert.equal(boot('?sky=dusk', storage, now).dataset.sky, 'dusk')
  assert.deepEqual(writes, [])
})

test('at 20:02 first paint ignores old local choices and scopes manual daylight to one tab', () => {
  const now = local(27, 20, 2)
  const daylight = resolveSky('light', now).value
  const tab = { getItem: (key) => (key === tabSkyKey ? daylight : null) }
  const oldTimer = 'light@' + Number(local(28, 6))
  for (const old of [null, daylight, 'dusk', 'clock', oldTimer, 'fixed-invalid']) {
    const storage = { getItem: (key) => (key === sceneKey ? 'headland' : old) }
    for (const path of ['/', '/listen/', '/notes/sunset.html']) {
      const fresh = boot('', storage, now, path)
      assert.equal(fresh.dataset.sky, 'night')
      assert.equal(fresh.dataset.scene, 'headland')
      assert.equal(boot('', storage, now, path, tab).dataset.sky, 'day')
      assert.equal(boot('?sky=dusk', storage, now, path, tab).dataset.sky, 'dusk')
    }
  }
  const locked = { getItem: (key) => (key === skyKey ? 'fixed-dusk' : 'headland') }
  assert.equal(boot('', locked, now, '/', tab).dataset.sky, 'dusk')
  assert.equal(boot('?sky=night', locked, now, '/', tab).dataset.sky, 'night')
})

test('a sleeping tab drops stale overrides and either storage can be unavailable', () => {
  const now = local(27, 18, 59)
  const choice = resolveSky(skyChoice('day', 'until'), now).value
  const tab = { getItem: () => choice }
  const blocked = {
    getItem() {
      throw Error('Storage unavailable')
    }
  }
  const fixed = { getItem: (key) => (key === skyKey ? 'fixed-dark' : 'rail') }
  assert.equal(boot('', blocked, now, '/', tab).dataset.sky, 'day')
  assert.equal(boot('', blocked, local(27, 19), '/', tab).dataset.sky, 'night')
  assert.equal(boot('', fixed, now, '/', blocked).dataset.sky, 'night')
  assert.equal(boot('', blocked, now, '/', blocked).dataset.sky, 'dusk')
})

test('only the active poster is requested at high priority, with matching preview and textures', () => {
  for (const compact of [false, true]) {
    for (const scene of sceneIds)
      for (const season of seasonIds)
        for (const sky of ['day', 'dusk', 'night']) {
          const requests = []
          let placeholder
          const root = {
            dataset: { scene, season, sky },
            style: {
              setProperty(k, v) {
                if (k === '--poster-preview') placeholder = v
              }
            }
          }
          class FakeImage {
            set src(value) {
              requests.push([value, this.fetchPriority])
            }
            decode() {
              return new Promise(() => {})
            }
          }
          runInNewContext(primeHero, {
            window: {},
            document: { documentElement: root },
            Image: FakeImage,
            matchMedia(query) {
              assert.equal(query, '(max-width: 720px)')
              return { matches: compact }
            }
          })
          const expected = (compact ? '/compact' : '') + sceneImage(sky, scene, false, season)
          assert.deepEqual(requests, [[expected, 'high']])
          assert.equal(posterImage(sky, scene, season, compact), expected)
          assert.equal(root.dataset.poster, 'waiting')
          assert.match(placeholder, /^url\(data:image\/webp;base64,/)
        }
  }
})
