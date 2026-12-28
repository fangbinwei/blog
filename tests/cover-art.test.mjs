import { test } from 'node:test'
import assert from 'node:assert/strict'
import { coverArt } from '../.vitepress/theme/coverArt.mjs'

const themes = ['air', 'headland', 'ridges', 'bridge', 'stars', 'lake', 'reflection', 'cabin']

test('each cover is reproducible and independent of render order', () => {
  const seed = '/笔记/☁️.html'
  const first = themes.map((theme) => coverArt({ theme, seed }))
  for (const [index, theme] of themes.entries()) {
    assert.notDeepEqual(coverArt({ theme, seed: '0' }), first[index])
    assert.deepEqual(coverArt({ theme, seed }), first[index])
    assert.doesNotMatch(JSON.stringify(first[index]), /NaN|Infinity|undefined|null/)
  }
  const { sun, subject } = coverArt({ theme: 'air', seed: '1024' })
  assert.deepEqual(sun, { x: 37.3, y: 27.5, radius: 8.9 })
  assert.deepEqual(subject, { x: 111.5, y: 58.3, scale: 0.74, facing: 1 })
})

test('airship clears the sun and the sides trimmed by the 4:3 mobile frame', () => {
  for (let i = 0; i < 1000; i++) {
    const seed = '/notes/' + i + '.html'
    const {
      sun,
      subject: { x, y, facing, scale }
    } = coverArt({ theme: 'air', seed })
    const center = facing < 0 ? x : 180 - x
    const light = facing < 0 ? sun.x : 180 - sun.x
    assert.ok(center - 63 * scale >= 10, seed)
    assert.ok(light - sun.radius - (center + 52 * scale) >= 7.8, seed)
    assert.ok(y - 39 * scale >= 10 && y + 44 * scale < 111, seed)
  }
})

test('lake motifs vary and constellation points stay above the highest ridge', () => {
  const motifs = new Set()
  for (let i = 0; i < 64; i++) {
    const seed = String(i)
    motifs.add(coverArt({ theme: 'lake', seed }).lake.motif)
    const { constellation } = coverArt({ theme: 'stars', seed })
    assert.equal(constellation.points.length, 6)
    for (const [x, y] of constellation.points)
      assert.ok(x >= 16 && x <= 164 && y >= 10 && y <= 48, seed)
  }
  assert.deepEqual(motifs, new Set(['canoe', 'sail', 'lodge']))
})
