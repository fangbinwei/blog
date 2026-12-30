import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSunCycle, skyProgress } from '../.vitepress/theme/sunCycle.mjs'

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
      assert.equal(sky.dawn, 0)
      assert.equal(sky.night, sky.progress >= 0.48)
      assert.equal(sky.moving, sky.progress !== to)
    }
    assert.equal(sky.progress, to)
    if (to === dusk) assert.equal(sky.sky, 'dusk')
    assert.equal(sky.moving, false)
  }
})

test('a stalled transition stays on the last frame until explicitly finished', () => {
  const sky = createSunCycle(0)
  sky.setTarget(1)
  for (let i = 0; i < 15; i++) sky.advance(100, true)
  const frame = sky.progress
  sky.setTarget(0.26)
  assert.equal(sky.progress, frame)
  sky.advance(100, true)
  assert.ok(sky.progress < frame)
  const stalled = sky.progress
  sky.advance(1600, false)
  assert.equal(sky.progress, stalled)
  assert.ok(sky.moving)
  sky.finish()
  assert.equal(sky.progress, 0.26)
  assert.ok(!sky.moving && !sky.night)
  sky.setTarget(true)
  sky.advance(100, true)
  sky.finish(0.26)
  assert.equal(sky.progress, 0.26)
  assert.ok(!sky.moving && !sky.night)

  sky.finish(skyProgress.night)
  sky.setTarget(skyProgress.day)
  sky.advance(100, true)
  assert.equal(sky.dawn, 1)
  sky.finish()
  assert.equal(sky.dawn, 0)
  assert.equal(sky.sky, 'day')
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
    for (let i = 0; i < 16; i++) {
      sky.advance(100, true)
      if (night && sky.moving) {
        assert.equal(sky.dawn, 1)
        assert.notEqual(sky.sky, 'dusk')
      }
    }
    assert.equal(sky.progress, Number(night))
    assert.equal(sky.dawn, 0)
    assert.equal(sky.moving, false)
  }
})

test('a slow daylight texture preserves the whole sunrise without showing dusk', () => {
  const { night, day, dusk } = skyProgress
  const slow = createSunCycle(night)
  const cached = createSunCycle(night)
  slow.setTarget(day)
  cached.setTarget(day)
  // Repeated render ticks while the network is slow must not consume animation time.
  for (let i = 0; i < 300; i++) {
    slow.advance(16, false)
    assert.equal(slow.progress, night)
    assert.ok(slow.moving && slow.night)
  }
  let crossedHorizon = false
  for (let i = 0; i < 200 && slow.moving; i++) {
    const before = slow.progress
    const light = slow.daylight
    slow.advance(16, true)
    cached.advance(16, true)
    assert.equal(slow.progress, cached.progress)
    assert.equal(slow.dawn, slow.moving ? 1 : 0)
    assert.equal(slow.sky, slow.night ? 'night' : 'day')
    assert.ok(slow.daylight >= light)
    assert.ok(slow.progress < before)
    if (Math.abs(slow.progress - dusk) < 0.01) crossedHorizon = true
  }
  assert.ok(crossedHorizon)
  assert.equal(slow.progress, day)
  assert.ok(!slow.moving && !slow.night)
})

test('selecting dusk near the horizon lets the morning light fade before settling', () => {
  const { night, day, dusk } = skyProgress
  const sky = createSunCycle(night)
  sky.setTarget(day)
  for (let i = 0; i < 17; i++) sky.advance(100, true)
  sky.setTarget(dusk)
  assert.equal(sky.dawn, 1)
  sky.advance(100, true)
  assert.equal(sky.progress, dusk)
  assert.ok(sky.moving && sky.dawn > 0 && sky.dawn < 1)
  for (let i = 0; i < 3; i++) sky.advance(100, true)
  assert.equal(sky.dawn, 0)
  assert.equal(sky.sky, 'dusk')
  assert.equal(sky.moving, false)
})

test('rapid changes while waiting follow only the most recent target', () => {
  const { night, day, dusk } = skyProgress
  const sky = createSunCycle(night)
  for (const target of [day, dusk, night, day, dusk]) {
    sky.setTarget(target)
    sky.advance(2100, false)
    assert.equal(sky.progress, night)
    assert.equal(sky.moving, target !== night)
  }
  for (let i = 0; i < 30; i++) sky.advance(100, true)
  assert.equal(sky.progress, dusk)
  assert.ok(!sky.moving && !sky.night)
})
