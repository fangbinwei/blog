<script setup>
import { ref, inject, watch, onMounted, onUnmounted, computed } from 'vue'
import TrailTouch from './TrailTouch.vue'
import ScenePicker from './ScenePicker.vue'
import { scenes } from './scenes.mjs'
import { createSunCycle, skyProgress } from './sunCycle.mjs'
import { loadPoster } from './poster.mjs'
import { createCamera } from './camera.mjs'
import { createMistCycle } from './mistCycle.mjs'
import { Pause, Play } from '@lucide/vue'

defineProps({ listening: Boolean })
const switchSky = inject('switchSky')
const canvas = ref()
const clouds = ref()
const backdrop = ref()
const paused = ref(false)
const available = ref(false)
const touch = ref(false)
const running = ref(false)
const camera = createCamera()
const { displayedScene, displayedSky, switchScene, displayedPoster } = inject('sceneSchedule')
const selected = computed(() => displayedScene.value.id)
const artwork = computed(() => ({
  ...(scenes.find((item) => item.id === selected.value) || scenes[0]),
  season: displayedScene.value.season
}))
const skyStyle = computed(() => {
  const orbit = artwork.value.orbit
  return { '--sun-x': orbit[0] * 100 + '%', '--sun-y': orbit[1] * 100 + '%' }
})
const rendered = ref(false)
let dispose

onMounted(() => {
  const el = canvas.value
  const hero = el.closest('.hero')
  const main = hero.closest('main')
  const header = document.querySelector('header.overlay')
  const veil = clouds.value
  const mist = createMistCycle()
  let fog, createMist, arrival, mistLight
  const reduce = matchMedia('(prefers-reduced-motion: reduce)')
  // Keep the decoded image itself under the canvas. Assigning the same URL
  // to a CSS background can start a second request when caching is disabled.
  const root = document.documentElement
  let prepared,
    animate,
    ready = false,
    start
  const cancelPoster = loadPoster((poster) => {
    prepared = poster
    showBackdrop(poster.phase)
  })
  function showBackdrop(phase) {
    if (prepared?.phase !== phase || !backdrop.value) return
    const image = prepared.image
    if (backdrop.value.firstElementChild !== image) backdrop.value.replaceChildren(image)
    displayedPoster.value = image
    if (!ready) {
      ready = true
      cancelPoster()
      root.dataset.poster = 'ready'
      start?.()
    }
  }
  let stopMotion
  dispose = () => {
    stopMotion?.()
    cancelPoster()
    displayedPoster.value = null
    delete root.dataset.poster
    root.style.removeProperty('--poster-preview')
  }
  switchSky.value = (phase, image) => {
    if (mist.entering) {
      arrival = { phase, image }
      return true
    }
    prepared = { phase, image }
    showBackdrop(displayedSky.value)
    return animate?.(phase, image)
  }
  watch(displayedSky, showBackdrop)

  const events = new AbortController()
  const options = { signal: events.signal }
  let scene,
    loading = false,
    visible = false,
    frame,
    last,
    elapsed = 0
  const hasTouch = navigator.maxTouchPoints > 0 || matchMedia('(any-pointer: coarse)').matches
  touch.value = hasTouch && !reduce.matches
  const desktop = matchMedia('(min-width: 721px) and (any-hover: hover) and (any-pointer: fine)')
  const active = () => ready && !paused.value && visible && !document.hidden && available.value

  const cycle = createSunCycle(skyProgress[displayedSky.value])
  function endMist() {
    mist.finish()
    hero.classList.remove('misting')
  }
  switchScene.value = (reveal, changed, image, phase) => {
    arrival = image ? { phase, image } : null
    function commit() {
      reveal()
      prepared = arrival
      arrival = null
      if (prepared) {
        cycle.finish(skyProgress[prepared.phase])
        clearSkyStyles()
        displayedSky.value = prepared.phase
        showBackdrop(prepared.phase)
      } else backdrop.value?.replaceChildren()
    }
    if (changed && image && active() && scene && createMist && !reduce.matches) {
      try {
        fog ??= createMist(veil, el)
        if (!mist.active) mistLight = displayedSky.value
        mist.begin(commit)
        hero.classList.add('misting')
        return
      } catch {
        createMist = null
      }
    }
    mist.begin(commit)
    endMist()
  }
  if (!window.WebGL2RenderingContext || !window.IntersectionObserver || !window.ResizeObserver)
    return
  veil.addEventListener(
    'webglcontextlost',
    () => {
      createMist = null
      endMist()
    },
    options
  )
  const stops = [
    [0, 'day'],
    [skyProgress.dusk, 'dusk'],
    [0.5, 'twilight'],
    [1, 'night']
  ]
  animate = (phase, image) => {
    if (!active() || !scene || reduce.matches) return false
    cycle.setTarget(skyProgress[phase])
    if (!cycle.moving) clearSkyStyles()
    else scene.prepareSky(phase, image)
    return true
  }

  function clearSkyStyles() {
    hero.style.removeProperty('--sky')
    hero.style.removeProperty('--daylight')
    hero.style.removeProperty('--afterglow')
    header?.style.removeProperty('--afterglow')
    clearDawn()
  }

  function clearDawn() {
    main.classList.remove('sunrise')
    main.style.removeProperty('--morning-light')
    main.style.removeProperty('--morning-mix')
    main.style.removeProperty('--blue-hour')
  }

  function updateSky(finish = false, dt = 0) {
    if (!cycle.moving) return
    // The destination poster has already decoded. It is safe to use when a
    // texture upload fails, but a pending upload must never skip the orbit.
    if (finish || scene?.skyFailed) cycle.finish()
    else cycle.advance(dt, scene.skyReady)
    // Continue the sky above the crop and under the panorama's feathered edges.
    const p = cycle.progress
    if (cycle.moving) {
      const index = Math.max(
        1,
        stops.findIndex(([position]) => position >= p)
      )
      const [to, end] = stops[index]
      const [from, start] = stops[index - 1]
      const f = (p - from) / (to - from)
      // Keep the soft top of the mobile sky in step with the sun, particularly
      // when the navigation changes to light text in the opposite direction.
      const mix = f * f * (3 - 2 * f)
      const { dawn, daylight } = cycle
      const glow = (end === 'dusk' ? mix : start === 'dusk' ? 1 - mix : 0) * (1 - dawn)
      const light = (start === 'day' ? 1 - mix : 0) * (1 - dawn) + daylight * dawn
      hero.style.setProperty('--daylight', light)
      hero.style.setProperty('--afterglow', glow)
      header?.style.setProperty('--afterglow', glow)
      const evening = `color-mix(in srgb, var(--${start}-sky), var(--${end}-sky) ${100 * mix}%)`
      if (dawn) {
        if (!main.classList.contains('sunrise')) main.classList.add('sunrise')
        main.style.setProperty('--morning-light', `${100 * daylight}%`)
        main.style.setProperty('--morning-mix', `${100 * dawn}%`)
        const mist = 4 * daylight * (1 - daylight)
        main.style.setProperty('--blue-hour', `${100 * mist * mist * dawn}%`)
      } else if (main.classList.contains('sunrise')) clearDawn()
      let sky = evening
      if (dawn === 1) sky = 'var(--morning-sky)'
      else if (dawn) sky = `color-mix(in srgb, ${evening}, var(--morning-sky) var(--morning-mix))`
      hero.style.setProperty('--sky', sky)
    } else clearSkyStyles()
    displayedSky.value = cycle.sky
  }

  function render() {
    scene?.draw(elapsed, cycle.progress, camera.pose, running.value, false, cycle)
  }

  function tick(now) {
    const dt = now - last
    // At 30 fps the fast propeller skips almost ten degrees per frame.
    // Reserve the higher idle rate for the close-up on fine-pointer desktops.
    const flight = selected.value === 'air' && desktop.matches && !reduce.matches
    if (dt >= 1000 / (camera.moving || cycle.moving || mist.active || flight ? 60 : 30) - 1) {
      last = now
      elapsed += Math.min(dt, 80) / 1000
      camera.advance(Math.min(dt, 80))
      updateSky(false, dt)
      render()
      if (mist.active) {
        mist.advance(dt)
        if (mist.active) fog.draw(mist, mistLight, artwork.value)
        else endMist()
      }
    }
    frame = requestAnimationFrame(tick)
  }

  function stop() {
    cancelAnimationFrame(frame)
    endMist()
    fog?.dispose()
    fog = null
    updateSky(true)
    scene?.dispose()
    scene = null
    rendered.value = false
    available.value = false
  }

  async function sync() {
    cancelAnimationFrame(frame)
    running.value = active()
    if (!active()) {
      endMist()
      if (cycle.moving || camera.pose.zoom || camera.moving) {
        updateSky(true)
        camera.center(true)
        render()
      }
      return
    }
    if (loading) return
    if (!scene) {
      loading = true
      try {
        const trail = await import('./trail.js')
        if (!active() || events.signal.aborted) return
        scene = trail.createTrail(el, artwork.value)
        scene.select(artwork.value, prepared)
        createMist = trail.createMist
        resize()
        rendered.value = true
      } catch {
        stop()
        return
      } finally {
        loading = false
      }
    }
    last = performance.now()
    frame = requestAnimationFrame(tick)
  }

  function resize() {
    if (!scene) return
    const scale = Math.min(devicePixelRatio, 2, 2600 / el.clientWidth)
    el.width = Math.round(el.clientWidth * scale)
    el.height = Math.round(el.clientHeight * scale)
    render()
  }

  start = sync
  const view = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting
    sync()
  })
  const size = new ResizeObserver(resize)
  view.observe(hero)
  size.observe(el)
  // The navigation sits above the hero as a sibling. Listen across both,
  // without capturing events or interfering with links and text selection.
  function reset() {
    camera.center()
  }
  window.addEventListener(
    'pointermove',
    (e) => {
      if (!active() || !desktop.matches || reduce.matches || e.pointerType !== 'mouse') return
      if (
        !e.target.closest('.hero, header.overlay') ||
        e.target.closest('dialog, .scene-controls')
      ) {
        reset()
        return
      }
      const rect = hero.getBoundingClientRect()
      camera.aim((e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height)
    },
    options
  )
  document.documentElement.addEventListener('pointerleave', reset, options)
  window.addEventListener('blur', reset, options)
  window.addEventListener('scroll', reset, options)
  desktop.addEventListener('change', reset, options)
  el.addEventListener('webglcontextlost', stop, options)
  document.addEventListener('visibilitychange', sync, options)
  reduce.addEventListener(
    'change',
    () => {
      touch.value = hasTouch && !reduce.matches
      paused.value = reduce.matches
    },
    options
  )
  paused.value = reduce.matches || !!navigator.connection?.saveData || navigator.deviceMemory <= 2
  available.value = true
  watch(artwork, (item) => {
    updateSky(true)
    camera.center(true)
    scene?.select(item, prepared)
    render()
  })
  watch(paused, sync)
  watch(displayedSky, (phase) => {
    // Also support changes coming from another tab or the static fallback.
    if (!cycle.moving && skyProgress[phase] !== cycle.progress) {
      cycle.finish(skyProgress[phase])
      clearSkyStyles()
      render()
    }
  })
  stopMotion = () => {
    events.abort()
    view.disconnect()
    size.disconnect()
    stop()
  }
})
onUnmounted(() => {
  switchSky.value = null
  switchScene.value = null
  dispose?.()
})
</script>
<template>
  <div class="panorama" :data-scene="selected" :style="skyStyle" aria-hidden="true">
    <div ref="backdrop" class="backdrop" />
    <span v-if="!rendered" class="disc" />
    <canvas ref="canvas" />
  </div>
  <canvas ref="clouds" class="mist" aria-hidden="true" />
  <div class="scene-controls">
    <ScenePicker v-if="!listening" />
    <TrailTouch v-if="touch && available && !paused" :camera="camera" :active="running" />
    <button
      v-if="available"
      class="motion"
      :aria-label="paused ? '播放头图动画' : '暂停头图动画'"
      :title="paused ? '播放头图动画' : '暂停头图动画'"
      @click="paused = !paused"
    >
      <Play v-if="paused" /><Pause v-else />
      <span v-if="listening">动画</span>
    </button>
  </div>
</template>
<style scoped>
/* With scripting off, the panorama keeps its original CSS background. */
:root[data-scene] .panorama {
  background-image: none;
}
:root[data-poster] .panorama::after {
  content: '';
  position: absolute;
  inset: -2%;
  background: var(--poster-preview, none) center / 100% 100% no-repeat;
  filter: blur(9px);
  pointer-events: none;
}
:root[data-poster='waiting'] .panorama :is(canvas, .disc) {
  visibility: hidden;
}
:root[data-poster='ready'] .panorama::after {
  opacity: 0;
  visibility: hidden;
}
@media (prefers-reduced-motion: no-preference) {
  :root[data-poster='ready'] .panorama::after {
    transition:
      opacity 360ms ease-out,
      visibility 0s 360ms;
  }
}
/* A lost WebGL context can present opaque white. Keep the layout dimensions
   for resize measurements, but show only the static scene and its disc. */
.disc + canvas {
  visibility: hidden;
}
.mist {
  z-index: -1;
  pointer-events: none;
  visibility: hidden;
}
.misting .mist {
  visibility: visible;
}
.backdrop :deep(img),
canvas {
  display: block;
  width: 100%;
  height: 100%;
  position: absolute;
  inset: 0;
}
.disc {
  position: absolute;
  left: var(--sun-x);
  top: var(--sun-y);
  transform: translate(-50%, -50%);
  width: 3.55%;
  aspect-ratio: 1;
  border-radius: 50%;
  background: #fff7bf;
  box-shadow: 0 0 32px 8px #ffd576ac;
}
:root[data-sky='dusk'] .disc {
  display: none;
}
.dark .disc {
  background: #fff8dc;
  box-shadow: 0 0 30px 5px #c3deff55;
}
/* Match the offset shadow in the WebGL moon, including before the first frame. */
.dark .panorama[data-scene='rail'] .disc {
  background: radial-gradient(circle at 73.3% 38.5%, #fff0c20d 44%, #fff0c2 47%);
}
.panorama:not([data-scene='rail']) .disc {
  width: 2.25%;
  background: #fffbea;
}
.scene-controls {
  position: absolute;
  bottom: 16px;
  right: clamp(14px, 2vw, 32px);
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 8px;
}
.scene-controls :deep(.scenes),
.motion {
  color: #fff;
  border: 1px solid #fff5;
  background: #06162ac9;
  border-radius: 24px;
  height: 34px;
  display: flex;
  justify-content: center;
  align-items: center;
  padding-inline: 12px;
  gap: 5px;
  font-size: 12px;
}
.motion {
  width: 34px;
  padding: 0;
}
@media (max-width: 720px) {
  .scene-controls {
    bottom: 11px;
  }
}
.motion:has(span) {
  width: auto;
  padding: 0 11px;
}
.scene-controls :deep(.scenes:hover),
.motion:hover:not(:disabled) {
  background: #06162aec;
  color: var(--gold);
}
</style>
