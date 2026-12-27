import { computed, onMounted, onUnmounted, provide, ref, shallowRef, watch } from 'vue'
import {
  sceneIds,
  intervals,
  sceneKey,
  skyKey,
  scenePreview,
  resolveScene,
  resolveSky,
  sceneImage
} from './scenes.mjs'

export function useSceneSchedule(isDark, listening) {
  const scene = shallowRef({ id: sceneIds[0], hours: 0 })
  const sky = shallowRef(resolveSky('clock', new Date()))
  const switchSky = shallowRef()
  const memory = new Map()
  const target = ref(false)
  let timer, events, pending, pendingSky
  function read(key) {
    if (memory.has(key)) return memory.get(key)
    try {
      return localStorage.getItem(key)
    } catch {
      return null
    }
  }
  function save(key, value) {
    try {
      localStorage.setItem(key, value)
      memory.delete(key)
    } catch {
      memory.set(key, value)
    }
  }

  function setSky(night, manual = false) {
    if (night === target.value) return
    target.value = night
    pendingSky = null
    if (switchSky.value?.(night)) return
    // A static panorama has no WebGL crossfade to cover a slow image request.
    // Hold the whole view (including contrast and navigation) until it is ready.
    if (listening.value && night !== isDark.value) {
      const image = new Image()
      pendingSky = image
      image.src = sceneImage(night ? 'night' : 'day', scene.value.id)
      const finish = () => {
        if (pendingSky !== image) return
        pendingSky = null
        isDark.value = night
      }
      image.decode().then(finish, finish)
      return
    }
    const change = () => {
      isDark.value = night
    }
    if (
      manual &&
      document.startViewTransition &&
      !matchMedia('(prefers-reduced-motion: reduce)').matches
    )
      document.startViewTransition(change)
    else change()
  }

  function applySky(mode, manual = false) {
    const next = resolveSky(mode, new Date())
    if (manual || (mode && mode !== next.value)) save(skyKey, next.value)
    sky.value = next
    setSky(next.night, manual)
  }

  function toggleTheme() {
    const mode = target.value ? 'light' : 'dark'
    applySky(sky.value.auto ? mode : 'fixed-' + mode, true)
    if (pending && listening.value) refresh()
    else schedule()
  }

  function setAutoSky(enabled) {
    applySky(enabled ? 'clock' : target.value ? 'fixed-dark' : 'fixed-light', true)
    schedule()
  }

  function apply(next) {
    // A different scene can finish decoding in the requested light first.
    if (pendingSky && (next.id !== scene.value.id || !listening.value)) {
      pendingSky = null
      isDark.value = target.value
    }
    document.documentElement.dataset.scene = next.id
    scene.value = next
  }

  function choose(id, hours) {
    // A personal choice ends an explicit URL preview, without losing other parameters.
    const url = new URL(location.href)
    if (url.searchParams.has('scene')) {
      url.searchParams.delete('scene')
      history.replaceState(history.state, '', url)
    }
    const next = hours ? { id, hours, until: Date.now() + hours * 3600000 } : { id, hours: 0 }
    save(sceneKey, hours ? JSON.stringify(next) : id)
    pending = null
    apply(next)
    schedule()
  }

  // A shareable listening view leaves the homepage rotation and its deadline intact.
  function previewScene(id) {
    const url = new URL(location.href)
    url.searchParams.set('scene', id)
    history.replaceState(history.state, '', url)
    refresh()
  }

  function schedule(until = scene.value.until) {
    clearTimeout(timer)
    if (document.hidden) return
    const next = Math.min(sky.value.until, until || Infinity)
    // Recheck the local clock after travel or a system time change.
    if (Number.isFinite(next))
      timer = setTimeout(refresh, Math.min(60000, Math.max(1, next - Date.now())))
  }

  function refresh() {
    if (document.hidden) return
    applySky(read(skyKey))
    const stored = read(sceneKey)
    const preview = scenePreview(location)
    const next = resolveScene(sceneIds, intervals, stored, preview, Date.now())
    if (next.hours && stored !== JSON.stringify(next)) save(sceneKey, JSON.stringify(next))

    // Decode the replacement before swapping the background of an open homepage.
    // Ignore a late load if a newer preference has since arrived.
    if (next.id !== scene.value.id && document.querySelector('.panorama')) {
      const image = new Image()
      pending = image
      image.src = sceneImage(sky.value.night ? 'night' : 'day', next.id)
      image
        .decode()
        .then(() => {
          if (pending !== image) return
          pending = null
          apply(next)
          schedule()
        })
        .catch(() => {
          if (pending !== image) return
          pending = null
          clearTimeout(timer)
          timer = setTimeout(refresh, 60000)
        })
    } else {
      pending = null
      apply(next)
    }
    schedule(next.until || Infinity)
  }

  if (typeof document !== 'undefined') {
    const root = document.documentElement
    if (root.dataset.sessionScene) memory.set(sceneKey, root.dataset.sessionScene)
    if (root.dataset.sessionSky) memory.set(skyKey, root.dataset.sessionSky)
    target.value = isDark.value = root.classList.contains('dark')
    watch(isDark, (value) => root.classList.toggle('dark', value), { flush: 'sync' })
  }
  onMounted(() => {
    scene.value = { id: document.documentElement.dataset.scene || sceneIds[0], hours: 0 }
    events = new AbortController()
    const options = { signal: events.signal }
    window.addEventListener('pageshow', refresh, options)
    window.addEventListener('focus', refresh, options)
    window.addEventListener(
      'storage',
      (event) => {
        if (!event.key || event.key === sceneKey || event.key === skyKey) refresh()
      },
      options
    )
    document.addEventListener('visibilitychange', refresh, options)
    watch(listening, refresh)
    refresh()
  })
  onUnmounted(() => {
    events?.abort()
    clearTimeout(timer)
    pending = null
    pendingSky = null
  })
  provide('switchSky', switchSky)
  provide('sceneSchedule', {
    selected: computed(() => scene.value.id),
    rotation: computed(() => scene.value.hours),
    preview: computed(() => scene.value.preview),
    sky,
    setAutoSky,
    previewScene,
    choose
  })
  return { toggleTheme, targetDark: target }
}
