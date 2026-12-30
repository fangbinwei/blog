import {
  sceneKey,
  skyKey,
  tabSkyKey,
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
  let stored, persistent, tab
  try {
    stored = localStorage.getItem('${sceneKey}')
    persistent = localStorage.getItem('${skyKey}')
  } catch {}
  try { tab = sessionStorage.getItem('${tabSkyKey}') } catch {}
  const modes = ${JSON.stringify(skyModes)}
  const mode = (${savedSky})(persistent, tab, modes)
  const sky = (${resolveSky})(mode, new Date(), location.search, modes)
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
