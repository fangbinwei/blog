import { posterImage, sceneImage } from './scenes.mjs'

// A cold navigation can arrive here before the app's parent has mounted.
// The head script has already resolved this tab's scene, sky and season.
export function loadPoster(paint) {
  const root = document.documentElement
  const { sky, scene, season } = root.dataset
  const url = posterImage(sky, scene, season)
  let img = window.__solaPoster
  delete window.__solaPoster
  let stopped = false,
    timer
  if (!root.dataset.poster) {
    root.dataset.poster = 'waiting'
    const key = sceneImage(sky, scene, false, season).split('?')[0]
    const apply = (images) => {
      if (!stopped) root.style.setProperty('--poster-preview', 'url(' + images[key] + ')')
    }
    if (window.__solaPreviews) apply(window.__solaPreviews)
    else import('../previews.json').then(({ default: images }) => apply(images)).catch(() => {})
  }
  function cancel() {
    if (stopped) return
    if (img && !img.complete) img.removeAttribute('src')
    stopped = true
    clearTimeout(timer)
    window.removeEventListener('online', recover)
  }
  function recover() {
    if (!stopped) request(0)
  }
  function request(attempt) {
    window.removeEventListener('online', recover)
    if (attempt || !img || img.getAttribute('src') !== url) {
      img = new Image()
      img.fetchPriority = 'high'
      // Retry the current size once, then try the other independent encoding.
      const alternate = posterImage(sky, scene, season, !url.startsWith('/compact/'))
      img.src = attempt === 2 ? alternate : attempt ? url + '&retry=1' : url
    }
    const pending = img
    function failed() {
      if (stopped || pending !== img) return
      clearTimeout(timer)
      if (!pending.complete) pending.removeAttribute('src')
      img = null
      if (attempt < 2 && navigator.onLine) {
        timer = setTimeout(() => request(attempt + 1), attempt ? 1250 : 500)
      } else {
        // Keep the inline landscape until connectivity returns or the reader switches.
        window.addEventListener('online', recover, { once: true })
      }
    }
    timer = setTimeout(failed, 12000)
    pending.decode().then(() => {
      if (stopped || pending !== img) return
      cancel()
      paint({ phase: sky, image: pending })
    }, failed)
  }
  request(0)
  return cancel
}
