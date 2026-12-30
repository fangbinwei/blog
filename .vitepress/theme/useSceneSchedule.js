import { useRoute } from 'vitepress'
import { computed, onMounted, onUnmounted, provide, ref, shallowRef, watch } from 'vue'
import {
  sceneIds,
  intervals,
  sceneKey,
  seasonKey,
  resolveSeason,
  skyKey,
  tabSkyKey,
  skyModes,
  savedSky,
  scenePreview,
  listeningHref,
  resolveScene,
  resolveSky,
  sceneImage
} from './scenes.mjs'

export function useSceneSchedule(isDark) {
  const route = useRoute()
  const scene = shallowRef({ id: sceneIds[0], hours: 0 })
  const season = shallowRef(resolveSeason(null, new Date()))
  const sky = shallowRef(resolveSky('clock', new Date()))
  const switchSky = shallowRef()
  const memory = new Map()
  const target = ref('day')
  const displayedSky = ref('day')
  const nextPhase = computed(() => ({ day: 'dusk', dusk: 'night', night: 'day' })[target.value])
  let timer, events, pending, pendingSky
  function storageFor(key) {
    return key === tabSkyKey || key === seasonKey ? sessionStorage : localStorage
  }
  function read(key) {
    if (memory.has(key)) return memory.get(key)
    try {
      return storageFor(key).getItem(key)
    } catch {
      return null
    }
  }
  function save(key, value) {
    try {
      const storage = storageFor(key)
      if (value === null) storage.removeItem(key)
      else storage.setItem(key, value)
      memory.delete(key)
    } catch {
      memory.set(key, value)
    }
  }

  function setSky(phase, manual = false) {
    if (phase === target.value) return
    target.value = phase
    pendingSky = null
    if (switchSky.value?.(phase)) return
    // A static panorama has no WebGL crossfade to cover a slow image request.
    // Hold the whole view (including contrast and navigation) until it is ready.
    if (document.querySelector('.panorama') && phase !== displayedSky.value) {
      const image = new Image()
      pendingSky = image
      image.src = sceneImage(phase, scene.value.id, false, season.value.id)
      const finish = () => {
        if (pendingSky !== image) return
        pendingSky = null
        displayedSky.value = phase
      }
      image.decode().then(finish, finish)
      return
    }
    const change = () => {
      if (target.value !== phase) return
      displayedSky.value = phase
    }
    if (
      manual &&
      document.startViewTransition &&
      !matchMedia('(prefers-reduced-motion: reduce)').matches
    )
      document.startViewTransition(change)
    else change()
  }

  function applySky(mode) {
    const manual = mode !== undefined
    if (manual) {
      const url = new URL(location.href)
      if (url.searchParams.has('sky')) {
        url.searchParams.delete('sky')
        history.replaceState(history.state, '', url)
      }
    }
    const persistent = read(skyKey)
    const tab = read(tabSkyKey)
    const next = resolveSky(mode ?? savedSky(persistent, tab), new Date(), location.search)
    if (!next.preview) {
      const lock = next.auto ? null : next.value
      const temporary = next.temporary ? next.value : null
      if (persistent !== lock) save(skyKey, lock)
      if (tab !== temporary) save(tabSkyKey, temporary)
    }
    sky.value = next
    setSky(next.phase, manual)
  }

  function chooseSky(phase) {
    const mode = skyModes[phase]
    applySky(sky.value.auto ? mode : 'fixed-' + mode)
    if (pending) refresh()
    else schedule()
  }

  function setAutoSky(enabled) {
    applySky(enabled ? 'clock' : 'fixed-' + skyModes[target.value])
    schedule()
  }

  function apply(next, when = season.value) {
    // A different scene can finish decoding in the requested light first.
    if (
      pendingSky &&
      (next.id !== scene.value.id ||
        when.id !== season.value.id ||
        !document.querySelector('.panorama'))
    ) {
      pendingSky = null
      displayedSky.value = target.value
    }
    document.documentElement.dataset.scene = next.id
    document.documentElement.dataset.season = when.id
    season.value = when
    scene.value = next
  }

  function chooseSeason(id) {
    const url = new URL(location.href)
    if (url.searchParams.has('season')) {
      url.searchParams.delete('season')
      history.replaceState(history.state, '', url)
    }
    save(seasonKey, id)
    pending = null
    apply(scene.value, resolveSeason(id, new Date()))
    schedule()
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
    // A fixed scene and a locked sky still need a season check after midnight.
    const next = Math.min(sky.value.until, until || Infinity)
    // Recheck the local clock after travel or a system time change.
    if (Number.isFinite(next) || season.value.auto)
      timer = setTimeout(refresh, Math.min(60000, Math.max(1, next - Date.now())))
  }

  function refresh() {
    if (document.hidden) return
    applySky()
    const when = resolveSeason(read(seasonKey), new Date(), location.search)
    const stored = read(sceneKey)
    const preview = scenePreview(location)
    const next = resolveScene(sceneIds, intervals, stored, preview, Date.now())
    if (next.hours && stored !== JSON.stringify(next)) save(sceneKey, JSON.stringify(next))

    // Decode the replacement before swapping the background of an open homepage.
    // Ignore a late load if a newer preference has since arrived.
    if (
      (next.id !== scene.value.id || when.id !== season.value.id) &&
      document.querySelector('.panorama')
    ) {
      const image = new Image()
      pending = image
      image.src = sceneImage(sky.value.phase, next.id, false, when.id)
      image
        .decode()
        .then(() => {
          if (pending !== image) return
          pending = null
          apply(next, when)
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
      apply(next, when)
    }
    schedule(next.until || Infinity)
  }

  if (typeof document !== 'undefined') {
    const root = document.documentElement
    season.value = resolveSeason(read(seasonKey), new Date(), location.search)
    if (root.dataset.sessionScene) memory.set(sceneKey, root.dataset.sessionScene)
    watch(
      displayedSky,
      (phase) => {
        root.dataset.sky = phase
        isDark.value = phase === 'night'
        root.classList.toggle('dark', isDark.value)
      },
      { flush: 'sync' }
    )
    target.value = displayedSky.value = root.dataset.sky || 'day'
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
    watch(() => route.path, refresh, { flush: 'post' })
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
    season,
    chooseSeason,
    chooseSky,
    displayedSky,
    setAutoSky,
    previewScene,
    choose
  })
  return {
    toggleTheme: () => chooseSky(nextPhase.value),
    nextPhase,
    listenUrl: computed(() => listeningHref(scene.value, sky.value, season.value))
  }
}
