// 0 = settled day, 1 = settled night. Both directions use the same timeline.
export function createSunCycle(night) {
  let progress = Number(night)
  let target = progress
  let waiting = 0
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
    get skyMix() {
      return 100 * progress * progress * (3 - 2 * progress)
    },
    setTarget(night) {
      target = Number(night)
      waiting = 0
    },
    finish(night = target) {
      progress = target = Number(night)
    },
    advance(ms, ready) {
      if (!ready) {
        waiting += ms
        // Never lock theme switching on a missing or slow texture.
        if (waiting > 1500) progress = target
        return
      }
      const step = Math.min(100, ms) / 2400
      progress = target ? Math.min(1, progress + step) : Math.max(0, progress - step)
    }
  }
}
