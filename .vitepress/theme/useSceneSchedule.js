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
  skyChoice,
  savedSky,
  scenePreview,
  listeningHref,
  resolveScene,
  resolveSky,
  posterImage
} from './scenes.mjs'

export function useSceneSchedule(isDark) {
  const route = useRoute()
  const scene = shallowRef({ id: sceneIds[0], hours: 0 })
  const switchScene = shallowRef()
  const displayedPoster = shallowRef(null)
  const season = shallowRef(resolveSeason(null, new Date()))
  const displayedScene = shallowRef({ id: sceneIds[0], season: season.value.id })
  const sky = shallowRef(resolveSky('clock', new Date()))
  const switchSky = shallowRef()
  const memory = new Map()
  const target = ref('day')
  const displayedSky = ref('day')
  const pendingSky = shallowRef(null)
  const skyLoading = computed(() => !!pendingSky.value)
  const nextPhase = computed(() => ({ day: 'dusk', dusk: 'night', night: 'day' })[target.value])
  let timer, events, pending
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

  function setSky(phase, manual, previous) {
    if (phase === target.value) return
    target.value = phase
    pendingSky.value = null
    // WebGL also hands the final frame to CSS, including on pause or context
    // loss. Keep the previous view until that handoff is safe.
    if (document.querySelector('.panorama')) {
      const image = new Image()
      pendingSky.value = { image, previous }
      image.fetchPriority = 'high'
      image.src = posterImage(phase, scene.value.id, season.value.id)
      image.decode().then(
        () => {
          if (pendingSky.value?.image !== image) return
          pendingSky.value = null
          if (!switchSky.value?.(phase, image)) displayedSky.value = phase
        },
        () => {
          if (pendingSky.value?.image !== image) return
          pendingSky.value = null
          target.value = previous.sky.phase
          sky.value = previous.sky
          if (manual) {
            if (read(skyKey) !== previous.persistent) save(skyKey, previous.persistent)
            if (read(tabSkyKey) !== previous.tab) save(tabSkyKey, previous.tab)
          }
          // The previous clock boundary can be in the past. Avoid immediately
          // retrying a failed automatic sunrise in a tight loop.
          clearTimeout(timer)
          timer = setTimeout(refresh, 60000)
        }
      )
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

  function applySky(choice) {
    const manual = choice !== undefined
    if (manual) {
      const url = new URL(location.href)
      if (url.searchParams.has('sky')) {
        url.searchParams.delete('sky')
        history.replaceState(history.state, '', url)
      }
    }
    const persistent = read(skyKey)
    const tab = read(tabSkyKey)
    const previous = pendingSky.value?.previous ?? { sky: sky.value, persistent, tab }
    const next = resolveSky(choice ?? savedSky(persistent, tab), new Date(), location.search)
    if (!next.preview) {
      const lock = next.mode === 'fixed' ? next.value : null
      const session = next.mode === 'tab' || next.mode === 'until' ? next.value : null
      if (persistent !== lock) save(skyKey, lock)
      if (tab !== session) save(tabSkyKey, session)
    }
    sky.value = next
    setSky(next.phase, manual, previous)
  }

  function chooseSky(phase, mode = sky.value.mode === 'clock' ? 'tab' : sky.value.mode) {
    applySky(skyChoice(phase, mode))
    if (pending) refresh()
    else schedule()
  }

  function apply(next, when = season.value, poster) {
    const changed = next.id !== scene.value.id
    const newSeason = when.id !== season.value.id
    // A different scene can finish decoding in the requested light first.
    if (pendingSky.value && (changed || newSeason || !document.querySelector('.panorama'))) {
      pendingSky.value = null
      if (!poster || !switchScene.value) displayedSky.value = target.value
    }
    // Commit the selection and its deadline immediately. The painted scene
    // and its CSS crop move together when the cloud bank reaches the camera.
    season.value = when
    scene.value = next
    if (!changed && !newSeason) return
    const reveal = () => {
      document.documentElement.dataset.scene = next.id
      document.documentElement.dataset.season = when.id
      displayedScene.value = { id: next.id, season: when.id }
    }
    if (switchScene.value) switchScene.value(reveal, changed, poster, target.value)
    else reveal()
  }

  function chooseSeason(id, poster) {
    const url = new URL(location.href)
    if (url.searchParams.has('season')) {
      url.searchParams.delete('season')
      history.replaceState(history.state, '', url)
    }
    save(seasonKey, id)
    pending = null
    apply(scene.value, resolveSeason(id, new Date()), poster)
    schedule()
  }

  function choose(id, hours, poster) {
    // A personal choice ends an explicit URL preview, without losing other parameters.
    const url = new URL(location.href)
    if (url.searchParams.has('scene')) {
      url.searchParams.delete('scene')
      history.replaceState(history.state, '', url)
    }
    const next = hours ? { id, hours, until: Date.now() + hours * 3600000 } : { id, hours: 0 }
    save(sceneKey, hours ? JSON.stringify(next) : id)
    pending = null
    apply(next, season.value, poster)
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

  async function prepareScene(next, when) {
    const phase = target.value
    const image = new Image()
    pending = image
    image.src = posterImage(phase, next.id, when.id)
    try {
      await image.decode()
    } catch {
      if (pending !== image) return
      pending = null
      clearTimeout(timer)
      timer = setTimeout(refresh, 60000)
      return
    }
    if (pending !== image) return
    // A simultaneous sky request may have failed and rolled back its
    // light. Never display this poster under a different sky.
    if (phase !== target.value) return prepareScene(next, when)
    pending = null
    apply(next, when, image)
    schedule()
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
      prepareScene(next, when)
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
    const id = document.documentElement.dataset.scene || sceneIds[0]
    displayedScene.value = { id, season: season.value.id }
    scene.value = { id, hours: 0 }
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
    pendingSky.value = null
  })
  provide('switchSky', switchSky)
  provide('sceneSchedule', {
    selected: computed(() => scene.value.id),
    displayedScene,
    displayedPoster,
    switchScene,
    rotation: computed(() => scene.value.hours),
    preview: computed(() => scene.value.preview),
    sky,
    skyLoading,
    season,
    chooseSeason,
    chooseSky,
    displayedSky,
    previewScene,
    choose
  })
  return {
    toggleTheme: () => chooseSky(nextPhase.value),
    skyLoading,
    nextPhase,
    listenUrl: computed(() => listeningHref(scene.value, sky.value, season.value))
  }
}
