// All three stops share one reversible orbit. At .26 the sun grazes the ridge.
export const skyProgress = { day: 0, dusk: 0.26, night: 1 }
export function createSunCycle(position) {
  let progress = Number(position)
  let target = progress
  return {
    get moving() {
      return progress !== target
    },
    get progress() {
      return progress
    },
    get night() {
      return progress >= 0.48
    },
    setTarget(position) {
      target = Number(position)
    },
    finish(position = target) {
      progress = target = Number(position)
    },
    advance(ms, ready) {
      // A slow download is not elapsed time on the sun's orbit.
      if (!ready) return
      const step =
        Math.min(100, ms) / (target === skyProgress.dusk && progress < target ? 4600 : 2400)
      progress =
        target > progress ? Math.min(target, progress + step) : Math.max(target, progress - step)
    }
  }
}
