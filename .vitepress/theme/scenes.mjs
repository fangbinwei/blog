// Orbit coordinates are fractions of the original 3:1 frame (x, y, horizon).
export const scenes = [
  { id: 'summit', title: '雪岭行者', medium: 'Blender · 写实', orbit: [0.65, 0.32, 0.5] },
  { id: 'headland', title: '海角灯塔', medium: 'Blender · 写实', orbit: [0.63, 0.425, 0.594] },
  { id: 'rail', title: '海岸列车', medium: '手绘动画', orbit: [0.59, 0.41, 0.626] },
  { id: 'air', title: '云上航行', medium: 'Blender · 幻想', orbit: [0.59, 0.42, 0.645] }
]
export const sceneKey = 'sola-scene'
export const skyKey = 'sola-sky'
export const tabSkyKey = 'sola-sky-tab'
export const sceneIds = scenes.map(({ id }) => id)
export const intervals = [1, 6, 24, 168]

// Match the CSS request even if a browser has cached an older render.
export function sceneImage(phase, id, thumbnail = false) {
  return `${thumbnail ? '/scenes/' : '/'}${phase}-${id}.webp?v=3`
}

// A change to the propeller sheet layout requires a fresh URL and matching GLSL.
export const motionSheet = { url: '/air-motion.webp?v=96', width: 1944, height: 1728 }

// The same functions run in the head before first paint and when a tab resumes.
export function scenePreview({ search }) {
  return new URLSearchParams(search).get('scene')
}

// Only forward explicit previews. Pinning a scheduled scene or sky in the
// URL would stop it following the reader's rotation or local clock.
export function listeningHref(scene, sky) {
  const params = new URLSearchParams()
  if (scene.preview) params.set('scene', scene.id)
  if (sky.preview) params.set('sky', sky.phase)
  const query = params.toString()
  return query ? '/listen/?' + query : '/listen/'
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

export const skyNames = { day: '白天', dusk: '黄昏', night: '夜晚' }
export const skyModes = { day: 'light', dusk: 'dusk', night: 'dark' }

// Only an explicit lock belongs to the whole site. Ignore old local overrides,
// even when their original deadline is still in the future.
export function savedSky(persistent, tab, modes = skyModes) {
  if (Object.values(modes).some((mode) => persistent === 'fixed-' + mode)) return persistent
  return tab?.includes('@') ? tab : null
}

// Stringified into the head. Preserve the original light/dark storage keys.
// A shared preview changes just this view, leaving the reader's clock intact.
export function resolveSky(value, now, search = '', storage = skyModes) {
  const phases = Object.keys(storage)
  const hour = now.getHours()
  const current = hour < 6 || hour >= 19 ? 'night' : hour < 17 ? 'day' : 'dusk'
  const boundary = new Date(now)
  boundary.setHours(hour < 6 ? 6 : hour < 17 ? 17 : hour < 19 ? 19 : 30, 0, 0, 0)
  const until = boundary.getTime()
  const locked = phases.find((phase) => value === 'fixed-' + storage[phase])
  const choice = phases.find(
    (phase) => value === storage[phase] || value === storage[phase] + '@' + until
  )
  const temporary = !!choice && choice !== current
  const preview = new URLSearchParams(search).get('sky')
  const phase = phases.includes(preview) ? preview : locked || choice || current
  return {
    phase,
    night: phase === 'night',
    auto: !locked,
    temporary,
    until: locked ? Infinity : until,
    value: locked ? value : temporary ? storage[choice] + '@' + until : 'clock',
    preview: phases.includes(preview)
  }
}
