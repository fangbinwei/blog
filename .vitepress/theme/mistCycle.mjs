// One bank of fog, even when a second choice arrives as it clears. The
// wind keeps moving forward while the optical depth changes direction.
export function createMistCycle() {
  let depth = 0
  let seconds = 0
  let reveal
  return {
    get depth() {
      return depth
    },
    get seconds() {
      return seconds
    },
    get active() {
      return !!reveal || depth > 0
    },
    get entering() {
      return !!reveal
    },
    begin(commit) {
      reveal = commit
    },
    advance(ms) {
      if (!this.active) return
      const dt = Math.min(100, ms) / 1000
      seconds += dt
      if (reveal) {
        depth = Math.min(1, depth + dt / 1.12)
        if (depth === 1) {
          const commit = reveal
          reveal = null
          commit()
        }
      } else {
        depth = Math.max(0, depth - dt / 1.36)
        if (!depth) seconds = 0
      }
    },
    finish() {
      const commit = reveal
      reveal = null
      seconds = depth = 0
      commit?.()
    }
  }
}
