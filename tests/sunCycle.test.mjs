import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSunCycle } from '../.vitepress/theme/sunCycle.mjs'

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
