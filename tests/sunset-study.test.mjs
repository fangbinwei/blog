import { test } from 'node:test'
import assert from 'node:assert/strict'
import { cape, clockAt, duration, skyAt, stops } from '../.vitepress/theme/SunsetStudy.mjs'

test('seeking and reversing keep the displayed frame on the homepage timeline', () => {
  for (const ms of [0, 1, 519, 760, 1200, 1640, 2249, duration]) {
    for (const forward of [true, false]) {
      const clock = clockAt(ms, forward)
      assert.equal(Math.round(clock.progress * duration), ms)
      clock.advance(35, true)
      assert.equal(
        Math.round(clock.progress * duration),
        Math.min(duration, Math.max(0, ms + (forward ? 35 : -35)))
      )
    }
  }
})

test('both horizon stops bisect the disc, which is fully hidden at the handoff', () => {
  const horizon = cape.orbit[2]
  const [day, setting, dusk, rising, night] = stops.map(([ms]) => skyAt(ms))
  assert.equal(day.mix, 0)
  assert.equal(night.mix, 1)
  assert.equal(setting.moon, false)
  assert.equal(rising.moon, true)
  assert.ok(Math.abs(setting.center - horizon) * 724 < 2)
  assert.ok(Math.abs(setting.center - rising.center) < 1e-8)
  assert.ok((dusk.center - horizon) * 724 > 156 * 0.15)
  assert.equal(dusk.warmth, 1)
  assert.equal(dusk.mix, 0.5)
})
