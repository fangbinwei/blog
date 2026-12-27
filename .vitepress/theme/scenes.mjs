// Orbit coordinates are fractions of the original 3:1 frame (x, y, horizon).
export const scenes = [
  { id: 'summit', title: '雪岭行者', medium: 'Blender · 写实', orbit: [0.65, 0.32, 0.5] },
  { id: 'headland', title: '海角灯塔', medium: 'Blender · 写实', orbit: [0.63, 0.425, 0.594] },
  { id: 'rail', title: '海岸列车', medium: '手绘动画', orbit: [0.59, 0.41, 0.626] },
  { id: 'air', title: '云上航行', medium: 'Blender · 幻想', orbit: [0.59, 0.42, 0.645] }
]
export const sceneKey = 'sola-scene'
export const skyKey = 'sola-sky'
export const sceneIds = scenes.map(({ id }) => id)
export const intervals = [1, 6, 24, 168]

// Match the CSS request even if a browser has cached an older render.
export function sceneImage(phase, id, thumbnail = false) {
  return `${thumbnail ? '/scenes/' : '/'}${phase}-${id}.webp${id === 'rail' ? '' : '?v=2'}`
}

// A change to the propeller sheet layout requires a fresh URL and matching GLSL.
export const motionSheet = { url: '/air-motion.webp?v=96', width: 1944, height: 1728 }

// The same functions run in the head before first paint and when a tab resumes.
export function scenePreview({ search, pathname }) {
  const id = new URLSearchParams(search).get('scene')
  return id || (pathname === '/listen/' ? 'headland' : null)
}

// Plain IDs remain fixed choices, including those from the comparison page.
export function resolveScene(ids, periods, stored, preview, now, random = Math.random) {
  if (ids.includes(preview)) return { id: preview, hours: 0, preview: true }
  if (ids.includes(stored)) return { id: stored, hours: 0 }
  let saved
  try {
    saved = JSON.parse(stored)
  } catch {}
  const hours = periods.includes(saved?.hours) ? saved.hours : 24
  const duration = hours * 3600000
  const prior = ids.includes(saved?.id) ? saved.id : null
  if (prior && Number.isFinite(saved.until) && saved.until > now && saved.until <= now + duration)
    return { id: prior, hours, until: saved.until }

  const choices = ids.filter((id) => id !== prior)
  const id = choices[Math.floor(random() * choices.length)] ?? ids[0]
  return { id, hours, until: now + duration }
}

// Shared with the pre-paint script. A temporary choice is valid only for this
// local half-day, even across midnight, a sleeping tab or a clock change.
export function resolveSky(value, now) {
  if (value === 'fixed-dark' || value === 'fixed-light')
    return { night: value === 'fixed-dark', auto: false, temporary: false, until: Infinity, value }

  const hour = now.getHours()
  const night = hour < 6 || hour >= 18
  const boundary = new Date(now)
  boundary.setHours(hour < 6 ? 6 : hour < 18 ? 18 : 30, 0, 0, 0)
  const until = boundary.getTime()
  const opposite = night ? 'light' : 'dark'
  const choice = opposite + '@' + until
  // Bare light/dark are also the old unbounded preferences. Date them once.
  const temporary = value === opposite || value === choice
  return {
    night: temporary ? !night : night,
    auto: true,
    temporary,
    until,
    value: temporary ? choice : 'clock'
  }
}
