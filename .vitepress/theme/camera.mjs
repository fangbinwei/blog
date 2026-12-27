// Coordinates are normalized to the full hero, including its overlaid navigation.
export function createCamera() {
  let u = 0,
    v = 0,
    hover = 0
  const pose = { x: 0, y: 0, zoom: 0 }
  const axis = (n) => Math.max(-1, Math.min(1, n * 2 - 1))
  return {
    pose,
    aim(x, y) {
      u = axis(x)
      v = axis(y)
      hover = 1
    },
    center(immediate = false) {
      u = v = hover = 0
      if (immediate) pose.x = pose.y = pose.zoom = 0
    },
    get moving() {
      return pose.x !== u || pose.y !== v || pose.zoom !== hover
    },
    advance(ms) {
      const ease = 1 - Math.exp(-ms / (hover ? 105 : 155))
      const approach = (value, target) =>
        Math.abs(value - target) < 0.0005 ? target : value + (target - value) * ease
      pose.x = approach(pose.x, u)
      pose.y = approach(pose.y, v)
      // Keep enough extra image beyond the viewport, even on rapid reversals.
      pose.zoom = Math.max(Math.abs(pose.x), Math.abs(pose.y), approach(pose.zoom, hover))
    }
  }
}

// Express the new screen normal in the phone's initial coordinate frame.
// Relative rotation avoids jumps when the heading goes from 359° to 0°.
export function createTilt() {
  let base
  const radians = Math.PI / 180
  const scale = (n) => Math.sign(n) * Math.min(1, Math.max(0, Math.abs(n) - 0.012) / 0.22)
  return ({ alpha, beta, gamma }, angle = 0) => {
    if (!Number.isFinite(beta) || !Number.isFinite(gamma)) return null
    const b = beta * radians,
      g = gamma * radians
    if (!base || angle !== base.angle) base = { alpha, b, g, angle }
    const a =
      Number.isFinite(base.alpha) && Number.isFinite(alpha) ? (alpha - base.alpha) * radians : 0
    const x = Math.cos(a) * Math.sin(g) + Math.sin(a) * Math.sin(b) * Math.cos(g)
    const y = Math.sin(a) * Math.sin(g) - Math.cos(a) * Math.sin(b) * Math.cos(g)
    const z = Math.cos(b) * Math.cos(g)
    const dx =
      Math.cos(base.g) * x - Math.sin(base.g) * (Math.cos(base.b) * z - Math.sin(base.b) * y)
    const dy = -Math.cos(base.b) * y - Math.sin(base.b) * z
    const r = angle * radians
    return [
      (1 + scale(dx * Math.cos(r) + dy * Math.sin(r))) / 2,
      (1 + scale(dy * Math.cos(r) - dx * Math.sin(r))) / 2
    ]
  }
}
