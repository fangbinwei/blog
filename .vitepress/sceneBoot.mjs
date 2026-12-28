import {
  sceneKey,
  skyKey,
  skyModes,
  sceneIds,
  intervals,
  scenePreview,
  resolveScene,
  resolveSky
} from './theme/scenes.mjs'

// Do this before CSS requests either panorama. Storage is optional in private tabs.
export const sceneBoot = `(() => {
  const root = document.documentElement
  let stored, mode
  try {
    stored = localStorage.getItem('${sceneKey}')
    mode = localStorage.getItem('${skyKey}')
  } catch {}
  const sky = (${resolveSky})(mode, new Date(), location.search, ${JSON.stringify(skyModes)})
  root.dataset.sky = sky.phase
  root.classList.toggle('dark', sky.night)
  if (!sky.preview && mode && mode !== sky.value) {
    try { localStorage.setItem('${skyKey}', sky.value) }
    catch { root.dataset.sessionSky = sky.value }
  }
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
