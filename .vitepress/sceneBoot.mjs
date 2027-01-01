import previews from './previews.json' with { type: 'json' }
import {
  sceneImage,
  posterImage,
  sceneKey,
  skyKey,
  tabSkyKey,
  seasonKey,
  seasonIds,
  resolveSeason,
  skyModes,
  savedSky,
  sceneIds,
  intervals,
  scenePreview,
  resolveScene,
  resolveSky
} from './theme/scenes.mjs'

// Do this before CSS requests either panorama. Storage is optional in private tabs.
export const sceneBoot = `(() => {
  const root = document.documentElement
  let stored, persistent, tab, season
  try {
    stored = localStorage.getItem('${sceneKey}')
    persistent = localStorage.getItem('${skyKey}')
  } catch {}
  try {
    tab = sessionStorage.getItem('${tabSkyKey}')
    season = sessionStorage.getItem('${seasonKey}')
  } catch {}
  const now = new Date()
  root.dataset.season = (${resolveSeason})(season, now, location.search, undefined, ${JSON.stringify(seasonIds)}).id
  const modes = ${JSON.stringify(skyModes)}
  const mode = (${savedSky})(persistent, tab, modes)
  const sky = (${resolveSky})(mode, now, location.search, modes)
  root.dataset.sky = sky.phase
  root.classList.toggle('dark', sky.night)
  const preview = (${scenePreview})(location)
  const scene = (${resolveScene})(${JSON.stringify(sceneIds)}, ${JSON.stringify(intervals)}, stored, preview, Date.now())
  root.dataset.scene = scene.id
  if (scene.hours) {
    const value = JSON.stringify(scene)
    if (stored !== value) {
      try { localStorage.setItem('${sceneKey}', value) }
      catch { root.dataset.sessionScene = value }
    }
  }
})()`

// Only the home and listening documents carry the small, same-crop placeholders.
// Hand the Image itself to Vue so even a no-cache response needs only one download.
export const primeHero = `(() => {
  const root = document.documentElement
  const { sky, scene, season } = root.dataset
  const sceneImage = ${sceneImage}
  const image = window.__solaPoster = new Image()
  image.fetchPriority = 'high'
  image.src = (${posterImage})(sky, scene, season)
  const previews = window.__solaPreviews = ${JSON.stringify(previews)}
  root.style.setProperty('--poster-preview', 'url(' + previews[sceneImage(sky,scene,false,season).split('?')[0]] + ')')
  root.dataset.poster = 'waiting'
  // The static picture must still work if the application bundle is unavailable.
  function reveal() {
    if (window.__solaPoster !== image) return
    const layer = document.querySelector('.panorama .backdrop')
    if (layer) {
      layer.replaceChildren(image)
      root.dataset.poster = 'ready'
    } else if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', reveal, { once: true })
    }
  }
  image.decode().then(reveal, () => {})
})()`
