import { createSunCycle } from './sunCycle.mjs'
import { scenes } from './scenes.mjs'

export const cape = scenes.find((scene) => scene.id === 'headland')
export const duration = 2400
export const stops = [
  [0, '白天'],
  [760, '日落'],
  [1200, '余晖'],
  [1640, '月升'],
  [duration, '夜晚']
]

// Rejoin the homepage clock at an arbitrary frame. Its safety cap limits a
// single advance to 100 ms, even when scrubbing over the full transition.
export function clockAt(ms, forward) {
  const cycle = createSunCycle(false)
  cycle.setTarget(true)
  for (let left = ms; left > 0; left -= 100) cycle.advance(Math.min(left, 100), true)
  cycle.setTarget(forward)
  return cycle
}

// Mirror the headland's orbit in trail.vert for the no-WebGL illustration.
const smooth = (t) => t * t * (3 - 2 * t)
export function skyAt(ms) {
  const t = ms / duration
  const travel = smooth(2 * Math.min(t, 1 - t))
  const [, start, horizon] = cape.orbit
  return {
    mix: smooth(t),
    warmth: Math.sin(Math.PI * t),
    moon: t >= 0.5,
    center: start + (horizon + 52 / 724 - start) * travel
  }
}
