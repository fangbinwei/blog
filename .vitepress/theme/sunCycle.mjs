// All three stops share one reversible orbit. At .26 the sun grazes the ridge.
export const skyProgress = { day: 0, dusk: 0.26, night: 1 }
export function createSunCycle(position) {
  let progress = Number(position)
  let target = progress
  // Reversing the orbit should retrace the same colours. Only a departure
  // from full night for day starts a sunrise.
  let dawn = 0
  return {
    get moving() {
      return progress !== target || (target === skyProgress.dusk && dawn > 0)
    },
    get progress() {
      return progress
    },
    get night() {
      return progress >= 0.48
    },
    get sky() {
      if (this.night) return 'night'
      return dawn || progress < skyProgress.dusk / 2 ? 'day' : 'dusk'
    },
    get dawn() {
      return dawn
    },
    get daylight() {
      return (1 - progress) ** 2 * (1 + 2 * progress)
    },
    setTarget(position) {
      target = Number(position)
      if (progress === skyProgress.night) dawn = Number(target === skyProgress.day)
    },
    finish(position = target) {
      progress = target = Number(position)
      dawn = 0
    },
    advance(ms, ready) {
      // A slow download is not elapsed time on the sun's orbit.
      if (!ready) return
      const dt = Math.min(100, ms)
      // A deliberate choice of dusk mid-sunrise can change the light even
      // when the sun is already at the correct height.
      if (target === skyProgress.dusk) dawn = Math.max(0, dawn - dt / 250)
      const step = dt / (target === skyProgress.dusk && progress < target ? 4600 : 2400)
      progress =
        target > progress ? Math.min(target, progress + step) : Math.max(target, progress - step)
      if (progress === target && target !== skyProgress.dusk) dawn = 0
    }
  }
}
