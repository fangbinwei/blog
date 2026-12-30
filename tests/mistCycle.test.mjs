import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createMistCycle } from '../.vitepress/theme/mistCycle.mjs'

function advanceFrames(mist, count) {
  for (let i = 0; i < count; i++) mist.advance(16)
}

test('the scene changes once at peak cover and the fog clears in about 2.5 seconds', () => {
  const mist = createMistCycle()
  const reveals = []
  assert.equal(mist.active, false)
  mist.begin(() => reveals.push(mist.depth))
  let elapsed = 0
  while (mist.active && elapsed < 3000) {
    const { entering, depth } = mist
    mist.advance(16)
    elapsed += 16
    assert.ok(entering ? mist.depth >= depth : mist.depth <= depth)
    if (mist.depth === 1) assert.deepEqual(reveals, [1])
  }
  assert.ok(elapsed >= 2400 && elapsed <= 2600)
  assert.deepEqual(reveals, [1])
  assert.equal(mist.active, false)
  assert.equal(mist.depth, 0)
  assert.equal(mist.seconds, 0)
})

test('another choice during entry replaces the pending scene without restarting', () => {
  const mist = createMistCycle()
  const scenes = []
  mist.begin(() => scenes.push('summit'))
  advanceFrames(mist, 35)
  const { depth, seconds } = mist
  assert.ok(mist.entering && depth > 0 && depth < 1)
  mist.begin(() => scenes.push('rail'))
  assert.equal(mist.depth, depth)
  assert.equal(mist.seconds, seconds)
  assert.deepEqual(scenes, [])
  advanceFrames(mist, 170)
  assert.deepEqual(scenes, ['rail'])
})

test('another choice during clearing reverses the fog while wind time keeps advancing', () => {
  const mist = createMistCycle()
  const scenes = []
  mist.begin(() => scenes.push('rail'))
  advanceFrames(mist, 100)
  const { depth, seconds } = mist
  assert.ok(!mist.entering && depth > 0 && depth < 1)
  mist.begin(() => scenes.push('air'))
  assert.equal(mist.depth, depth)
  assert.equal(mist.seconds, seconds)
  mist.advance(16)
  assert.ok(mist.depth > depth && mist.depth < 1)
  assert.ok(mist.seconds > seconds)
  assert.deepEqual(scenes, ['rail'])
  advanceFrames(mist, 170)
  assert.deepEqual(scenes, ['rail', 'air'])
  assert.equal(mist.active, false)
})

test('finishing commits a pending scene immediately and never repeats a completed swap', () => {
  for (const frames of [0, 35, 100]) {
    const mist = createMistCycle()
    let count = 0
    mist.begin(() => count++)
    advanceFrames(mist, frames)
    mist.finish()
    assert.equal(count, 1)
    assert.equal(mist.active, false)
    assert.equal(mist.depth, 0)
    assert.equal(mist.seconds, 0)
    mist.finish()
    mist.advance(16)
    assert.equal(count, 1)
    assert.equal(mist.seconds, 0)
  }
})

test('a stalled frame advances by at most 100 ms in either direction', () => {
  for (const frames of [0, 100]) {
    const mist = createMistCycle()
    const reference = createMistCycle()
    for (const cycle of [mist, reference]) {
      cycle.begin(() => {})
      advanceFrames(cycle, frames)
    }
    const { seconds } = mist
    mist.advance(3000)
    reference.advance(100)
    assert.ok(Math.abs(mist.seconds - seconds - 0.1) < 1e-9)
    assert.equal(mist.depth, reference.depth)
    assert.equal(mist.seconds, reference.seconds)
  }
})
