import { sceneImage, seasonIds } from '../../scripts/scene-assets.mjs'
export {
  seasonIds,
  seasonNames,
  sceneImage,
  airAsset,
  motionSheet
} from '../../scripts/scene-assets.mjs'

// Use the same colour plate for the CSS poster and both WebGL exposures.
// Keep this function serializable for the first request in <head>.
export function posterImage(phase, id, season, compact = matchMedia('(max-width: 720px)').matches) {
  return (compact ? '/compact' : '') + sceneImage(phase, id, false, season)
}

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
export const seasonKey = 'sola-season-tab'
export const sceneIds = scenes.map(({ id }) => id)
export const intervals = [1, 6, 24, 168]

// Also runs before first paint. Estimate the hemisphere from the representative
// city of the device time zone (IANA zone.tab), without requesting coordinates.
export function resolveSeason(value, now, search = '', zone, ids = seasonIds) {
  if (zone === undefined) {
    try {
      zone = Intl.DateTimeFormat().resolvedOptions().timeZone
    } catch {}
  }
  const [area, city] = (zone || '').split('/')
  const south = {
    America:
      'Argentina Buenos_Aires Cordoba Catamarca Mendoza Jujuy La_Paz Noronha Belem Fortaleza Recife Araguaina Maceio Bahia Sao_Paulo Campo_Grande Cuiaba Santarem Porto_Velho Manaus Eirunepe Rio_Branco Santiago Coyhaique Punta_Arenas Guayaquil Lima Asuncion Montevideo',
    Africa:
      'Luanda Bujumbura Gaborone Kinshasa Lubumbashi Brazzaville Nairobi Maseru Blantyre Maputo Windhoek Kigali Mbabane Dar_es_Salaam Johannesburg Lusaka Harare',
    Asia: 'Jakarta Pontianak Makassar Jayapura Dili',
    Atlantic: 'Stanley South_Georgia St_Helena',
    Indian: 'Cocos Christmas Chagos Comoro Antananarivo Mauritius Reunion Mahe Kerguelen Mayotte',
    Pacific:
      'Pago_Pago Rarotonga Easter Galapagos Fiji Kanton Enderbury Noumea Norfolk Nauru Niue Auckland Chatham Tahiti Marquesas Gambier Port_Moresby Bougainville Pitcairn Guadalcanal Fakaofo Tongatapu Funafuti Efate Wallis Apia'
  }
  const southern =
    area === 'Australia' ||
    area === 'Antarctica' ||
    (typeof south[area] === 'string' && south[area].split(' ').includes(city))
  const current = ids[Math.floor(((now.getMonth() + (southern ? 4 : 10)) % 12) / 3)]
  const preview = new URLSearchParams(search).get('season')
  const choice = ids.includes(preview) ? preview : value
  const auto = !ids.includes(choice)
  return { id: auto ? current : choice, current, auto, preview: ids.includes(preview) }
}

// The same functions run in the head before first paint and when a tab resumes.
export function scenePreview({ search }) {
  return new URLSearchParams(search).get('scene')
}

// Only forward explicit previews. Pinning a scheduled scene or sky in the
// URL would stop it following the reader's rotation or local clock.
export function listeningHref(scene, sky, season) {
  const params = new URLSearchParams()
  if (scene.preview) params.set('scene', scene.id)
  if (sky.preview) params.set('sky', sky.phase)
  if (season?.preview) params.set('season', season.id)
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

// A manual choice has no deadline unless the reader asks for one.
export function skyChoice(phase, mode = 'tab') {
  if (mode === 'clock') return 'clock'
  const name = skyModes[phase]
  return mode === 'tab' ? name : mode + '-' + name
}

// Only an explicit lock belongs to the whole site. Ignore old local overrides,
// even when their original deadline is still in the future.
export function savedSky(persistent, tab, modes = skyModes) {
  const names = Object.values(modes)
  if (names.some((name) => persistent === 'fixed-' + name)) return persistent
  return names.includes(tab) || tab?.includes('@') ? tab : null
}

// Stringified into the head. Preserve the original light/dark storage keys.
// A shared preview changes just this view, leaving the reader's clock intact.
export function resolveSky(value, now, search = '', storage = skyModes) {
  const hour = now.getHours()
  const current = hour < 6 || hour >= 19 ? 'night' : hour < 17 ? 'day' : 'dusk'
  const boundary = new Date(now)
  boundary.setHours(hour < 6 ? 6 : hour < 17 ? 17 : hour < 19 ? 19 : 30, 0, 0, 0)
  const until = boundary.getTime()
  let setting = { phase: current, mode: 'clock', value: 'clock', until }
  for (const [phase, name] of Object.entries(storage)) {
    const timer = 'until-' + name
    if (value === 'fixed-' + name) {
      setting = { phase, mode: 'fixed', value, until: Infinity }
    } else if (value === timer || value === timer + '@' + until) {
      setting = { phase, mode: 'until', value: timer + '@' + until, until }
    } else if (value === name || value === name + '@' + until) {
      // Keep an active legacy tab choice, dropping its implicit timer.
      setting = { phase, mode: 'tab', value: name, until: Infinity }
    }
  }
  const requested = new URLSearchParams(search).get('sky')
  const preview = Object.keys(storage).includes(requested)
  const phase = preview ? requested : setting.phase
  return { ...setting, phase, night: phase === 'night', preview }
}
