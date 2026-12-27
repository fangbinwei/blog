import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createCamera, createTilt } from '../.vitepress/theme/camera.mjs'

test('camera approaches the same view at different refresh rates', () => {
  const after = (fps) => {
    const camera = createCamera()
    camera.aim(0.9, 0.2)
    for (let n = 0; n < fps / 4; n++) camera.advance(1000 / fps)
    return camera.pose
  }
  const slow = after(60),
    fast = after(120)
  assert.ok(slow.x > 0 && slow.y < 0)
  for (const axis of ['x', 'y', 'zoom']) assert.ok(Math.abs(slow[axis] - fast[axis]) < 1e-6)
})

test('fast reversals stay inside the available margin and leaving restores the original view', () => {
  const camera = createCamera()
  for (const [x, y] of [
    [1, 0],
    [-1, 2],
    [0.34, 0.26],
    [0, 1]
  ]) {
    camera.aim(x, y)
    for (let n = 0; n < 12; n++) {
      camera.advance(16)
      const { x, y, zoom } = camera.pose
      assert.ok(Math.max(Math.abs(x), Math.abs(y)) <= zoom && zoom <= 1)
    }
  }
  camera.center()
  camera.advance(16)
  assert.ok(camera.moving && camera.pose.zoom > 0)
  for (let n = 0; n < 90; n++) camera.advance(16)
  assert.deepEqual(camera.pose, { x: 0, y: 0, zoom: 0 })
  assert.ok(!camera.moving)
  camera.aim(0, 0)
  camera.advance(16)
  camera.center(true)
  assert.deepEqual(camera.pose, { x: 0, y: 0, zoom: 0 })
})

test('tilt uses the first valid grip, ignores jitter and calibrates again after rotation', () => {
  const read = createTilt()
  assert.equal(read({ beta: null, gamma: 15 }), null)
  const neutral = [0.5, 0.5]
  assert.deepEqual(read({ beta: 58, gamma: 9, alpha: 359.9 }), neutral)
  assert.deepEqual(read({ beta: 58, gamma: 9.1, alpha: 0.1 }), neutral)
  assert.equal(read({ beta: 58, gamma: 25 })[0], 1)
  assert.deepEqual(read({ beta: 0, gamma: 50 }, 90), neutral)
  assert.ok(read({ beta: 8, gamma: 50 }, 90)[0] > 0.6)
  assert.deepEqual(read({ beta: 0, gamma: -50 }, -90), neutral)
  assert.ok(read({ beta: 8, gamma: -50 }, -90)[0] < 0.4)
})

test('tilt responds in both directions without compass data', () => {
  const read = createTilt()
  read({ alpha: null, beta: 35, gamma: 0 })
  assert.deepEqual(read({ beta: 55, gamma: 0 }), [0.5, 1])
  assert.deepEqual(read({ beta: 20, gamma: 0 }), [0.5, 0])
  assert.deepEqual(read({ beta: 35, gamma: -19 }), [0, 0.5])
})
