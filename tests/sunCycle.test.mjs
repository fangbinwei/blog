import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSunCycle } from '../.vitepress/theme/sunCycle.mjs'

test('dusk is a resting frame in both directions, including the first paint', () => {
  const dusk = 0.26
  for (const [from, to] of [
    [0, dusk],
    [1, dusk],
    [dusk, 1],
    [dusk, 0]
  ]) {
    const sky = createSunCycle(from)
    assert.equal(sky.progress, from)
    assert.equal(sky.moving, false)
    sky.setTarget(to)
    assert.ok(sky.moving)
    for (let i = 0; i < 30; i++) {
      const before = sky.progress
      sky.advance(100, true)
      assert.ok(Math.abs(to - sky.progress) <= Math.abs(to - before))
      assert.equal(sky.night, sky.progress >= 0.48)
      assert.equal(sky.moving, sky.progress !== to)
    }
    assert.equal(sky.progress, to)
    assert.equal(sky.moving, false)
  }
})

test('a moving or stalled sun can settle at dusk without jumping to night', () => {
  const sky = createSunCycle(0)
  sky.setTarget(1)
  for (let i = 0; i < 15; i++) sky.advance(100, true)
  const frame = sky.progress
  sky.setTarget(0.26)
  assert.equal(sky.progress, frame)
  sky.advance(100, true)
  assert.ok(sky.progress < frame)
  sky.advance(1600, false)
  assert.equal(sky.progress, 0.26)
  assert.ok(!sky.moving && !sky.night)
  sky.setTarget(true)
  sky.advance(100, true)
  sky.finish(0.26)
  assert.equal(sky.progress, 0.26)
  assert.ok(!sky.moving && !sky.night)
})

test('sunset and moonrise are reversible from the same frame in either direction', () => {
  for (const night of [false, true]) {
    const sky = createSunCycle(night)
    assert.equal(sky.night, night)
    sky.setTarget(!night)
    for (let i = 0; i < 14; i++) sky.advance(100, true)
    const middle = sky.progress
    assert.equal(sky.night, !night)
    assert.ok(middle > 0 && middle < 1)
    sky.setTarget(night)
    assert.equal(sky.progress, middle)
    for (let i = 0; i < 16; i++) sky.advance(100, true)
    assert.equal(sky.progress, Number(night))
    assert.equal(sky.moving, false)
  }
})

test('hold for textures, honor a second click and finish on timeout or when paused', () => {
  const sky = createSunCycle(false)
  sky.setTarget(true)
  sky.advance(400, false)
  assert.equal(sky.progress, 0)
  sky.setTarget(false)
  assert.ok(!sky.moving)
  sky.setTarget(true)
  sky.advance(1600, false)
  assert.equal(sky.progress, 1)
  sky.setTarget(false)
  sky.advance(100, true)
  sky.finish()
  assert.equal(sky.progress, 0)
  assert.equal(sky.moving, false)
})
