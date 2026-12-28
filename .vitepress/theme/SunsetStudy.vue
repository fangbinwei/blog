<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ArrowLeftRight, Pause, Play, Layers } from '@lucide/vue'
import { cape, clockAt, duration, skyAt, stops } from './SunsetStudy.mjs'
import { sceneImage } from './scenes.mjs'

const stage = ref()
const slider = ref()
const canvas = ref()
const ms = ref(stops[1][0])
const playing = ref(false)
const blend = ref(false)
const missing = ref(false)
const retry = ref(0)
const ready = ref(false)
const sky = computed(() => skyAt(ms.value))
const time = computed(() => (ms.value / 1000).toFixed(2))
const pct = (v) => (100 * v) / duration + '%'
// A positive zoom requests the textured background even at the two endpoints.
const pose = { x: 0, y: 0, zoom: Number.EPSILON }

let trail, clock, previous, frame, observer, sizes, motion, drag, deadline
let visible = false,
  seen = false,
  disposed = false,
  forward = true
const active = () => visible && !document.hidden
function paint() {
  if (ready.value && !blend.value && active()) {
    // Tie the beam, mist and water to the playhead too, so revisiting a
    // point in the article always renders exactly the same frame.
    trail.draw(1.15 + ms.value / 1000, ms.value / duration, pose, false)
  }
}
function tick(now) {
  if (!active()) return
  if (trail?.skyReady) ready.value = true
  // Keep the CSS study usable if texture upload fails or stalls.
  else if (trail && now > deadline) fallback()
  if (playing.value) {
    clock.advance(now - previous, true)
    previous = now
    ms.value = Math.round(clock.progress * duration)
    if (!clock.moving) playing.value = false
  }
  paint()
  if (playing.value || (trail && !ready.value)) frame = requestAnimationFrame(tick)
}
function sync() {
  cancelAnimationFrame(frame)
  if (!active()) return
  previous = performance.now()
  tick(previous)
}
function seek(value) {
  playing.value = false
  forward = true
  ms.value = Math.max(0, Math.min(duration, Math.round(value)))
  paint()
}
function play(reverse = false) {
  if (reverse) forward = !forward
  if (ms.value === 0 || ms.value === duration) forward = ms.value === 0
  clock = clockAt(ms.value, forward)
  playing.value = true
  sync()
}
function start(e) {
  if (!e.isPrimary || e.button !== 0) return
  playing.value = false
  drag = { id: e.pointerId, x: e.clientX, at: ms.value }
  stage.value.setPointerCapture(e.pointerId)
}
function move(e) {
  if (drag?.id === e.pointerId)
    seek(drag.at + (duration * (e.clientX - drag.x)) / stage.value.clientWidth)
}
function resize() {
  const h = Math.min(900, Math.round(stage.value.clientHeight * Math.min(devicePixelRatio, 2)))
  if (!h || canvas.value.height === h) return
  canvas.value.width = 3 * h
  canvas.value.height = h
  paint()
}
async function load() {
  seen = true
  try {
    const { createTrail } = await import('./trail.js')
    if (disposed) return
    resize()
    trail = createTrail(canvas.value, cape, { study: true })
    trail.prepareSky()
    deadline = performance.now() + 8000
    sync()
  } catch {
    fallback()
  }
}
function fallback() {
  ready.value = false
  trail?.dispose()
  trail = null
}
function enter(inView) {
  visible = inView
  if (visible && !seen) load()
  sync()
}
function stop() {
  playing.value = false
}
function compare() {
  blend.value = !blend.value
  paint()
}
function imageFailed() {
  stop()
  missing.value = true
}
function reload() {
  retry.value++
  missing.value = false
}
function jump(label) {
  const [at] = stops.find(([, name]) => label === name)
  blend.value = false
  seek(at)
  slider.value.focus({ preventScroll: true })
  stage.value.parentElement.scrollIntoView({ block: 'center', behavior: 'instant' })
}
defineExpose({ jump })
onMounted(() => {
  for (const img of stage.value.querySelectorAll('img')) {
    if (img.complete && !img.naturalWidth) imageFailed()
  }
  // No autoplay. A change to reduced motion also stops an active pass.
  motion = matchMedia('(prefers-reduced-motion: reduce)')
  motion.addEventListener('change', stop)
  document.addEventListener('visibilitychange', sync)
  if (window.ResizeObserver) {
    sizes = new ResizeObserver(resize)
    sizes.observe(stage.value)
  }
  if (window.IntersectionObserver) {
    observer = new IntersectionObserver(([entry]) => enter(entry.isIntersecting))
    observer.observe(stage.value)
  } else enter(true)
})
onUnmounted(() => {
  disposed = true
  cancelAnimationFrame(frame)
  motion.removeEventListener('change', stop)
  document.removeEventListener('visibilitychange', sync)
  observer?.disconnect()
  sizes?.disconnect()
  fallback()
})
</script>

<template>
  <div class="sunset-study" role="group" aria-label="海角灯塔的昼夜过渡">
    <div
      ref="stage"
      class="stage"
      @pointerdown="start"
      @pointermove="move"
      @lostpointercapture="drag = null"
    >
      <div class="frame" role="img" :aria-label="'海角灯塔，过渡到第 ' + time + ' 秒'">
        <div v-show="!ready || blend" :key="retry">
          <img
            v-for="period of ['day', 'night']"
            :key="period"
            class="plate"
            alt=""
            data-no-zoom
            loading="lazy"
            :src="sceneImage(period, cape.id) + (retry ? '&retry=' + retry : '')"
            :style="{ opacity: period === 'day' ? 1 : sky.mix }"
            @error="imageFailed"
          />
          <template v-if="!blend">
            <div class="glow" :style="{ opacity: sky.warmth }" />
            <div
              class="cut"
              :style="{ clipPath: 'inset(0 0 ' + (100 - 100 * cape.orbit[2]) + '% 0)' }"
            >
              <div
                class="disc"
                :class="{ moon: sky.moon }"
                :style="{ top: 100 * sky.center + '%', left: 100 * cape.orbit[0] + '%' }"
              />
            </div>
          </template>
        </div>
        <canvas
          ref="canvas"
          width="1440"
          height="480"
          :style="{ visibility: ready && !blend ? 'visible' : 'hidden' }"
          @webglcontextlost="fallback"
        />
      </div>
      <div v-if="missing && (!ready || blend)" class="missing" role="alert" @pointerdown.stop>
        <span>昼夜底图未能加载</span>
        <button type="button" @click="reload">重新加载</button>
      </div>
    </div>
    <div class="timeline">
      <input
        ref="slider"
        aria-label="昼夜进度"
        type="range"
        :min="0"
        :max="duration"
        :value="ms"
        :aria-valuetext="time + ' 秒，共 2.40 秒'"
        @input="seek(Number($event.target.value))"
      />
      <div class="stops">
        <button
          v-for="[at, label] in stops"
          :key="at"
          type="button"
          :style="{ left: pct(at) }"
          :aria-pressed="ms === at"
          @click="seek(at)"
        >
          {{ label }}
        </button>
      </div>
    </div>
    <div class="controls">
      <span class="time">{{ time }} <small>/ 2.40</small> 秒</span>
      <button type="button" :aria-pressed="blend" @click="compare"><Layers />仅叠化</button>
      <button type="button" @click="play(true)"><ArrowLeftRight />反向</button>
      <button type="button" class="play" @click="playing ? stop() : play()">
        <Pause v-if="playing" /><Play v-else />{{ playing ? '暂停' : '播放' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.sunset-study {
  container-type: inline-size;
  margin: 26px 0;
  font-size: 14px;
  color: var(--vp-c-brand-1);
}
.stage {
  aspect-ratio: 2.15;
  position: relative;
  overflow: hidden;
  isolation: isolate;
  background: var(--panel);
  border-radius: 12px;
  cursor: ew-resize;
  touch-action: pan-y pinch-zoom;
  user-select: none;
}
.frame {
  position: absolute;
  inset: 0 0 0 auto;
  height: 100%;
  aspect-ratio: 3;
  pointer-events: none;
}
.frame canvas,
.plate,
.glow,
.cut {
  position: absolute;
  inset: 0;
  height: 100%;
  width: 100%;
}
.missing {
  position: absolute;
  inset: 0;
  background: var(--panel);
  display: grid;
  align-content: center;
  justify-items: center;
  color: var(--vp-c-text-1);
  cursor: auto;
}
.missing button {
  text-decoration: underline;
}
.glow {
  background: radial-gradient(ellipse 41% 47% at 63% 59%, #ff8b4d99, #f976631f 70%, transparent);
}
.disc {
  position: absolute;
  width: 2.155%;
  aspect-ratio: 1;
  transform: translate(-50%, -50%);
  background: #ffe3a7;
  border-radius: 50%;
  box-shadow: 0 0 20px 9px #ffb56877;
}
.moon {
  background: #e1efff;
  box-shadow: 0 0 18px 6px #dceaff55;
}
.timeline {
  position: relative;
  height: 68px;
  margin: 5px 3px 0;
}
input {
  display: block;
  appearance: none;
  width: 100%;
  height: 40px;
  cursor: ew-resize;
  border-radius: 0;
  background: linear-gradient(90deg, #b8a179, #f4ac69 30%, #bf727b 50%, #575d87 70%, #354f71)
    center / calc(100% - 16px) 5px no-repeat;
}
input::-webkit-slider-thumb {
  appearance: none;
  width: 18px;
  height: 18px;
  background: var(--vp-c-brand-1);
  border: 2px solid var(--paper);
  border-radius: 50%;
  box-shadow: 0 0 0 1px var(--vp-c-divider);
}
input::-moz-range-thumb {
  width: 14px;
  height: 14px;
  background: var(--vp-c-brand-1);
  border: 2px solid var(--paper);
  border-radius: 50%;
}
.stops {
  position: relative;
  margin: 0 9px;
}
button {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 38px;
  gap: 6px;
  padding: 0 10px;
  font-weight: 550;
  white-space: nowrap;
  border-radius: 8px;
  color: var(--vp-c-brand-1);
}
.stops button {
  position: absolute;
  top: -6px;
  transform: translateX(-50%);
  font-size: 13px;
  padding: 0 8px;
  min-height: 32px;
  font-weight: 400;
  color: var(--vp-c-text-2);
}
.stops button:first-child {
  transform: translateX(-45%);
}
.stops button:last-child {
  transform: translateX(-55%);
}
.stops button::before {
  content: '';
  position: absolute;
  top: -9px;
  width: 1px;
  height: 5px;
  pointer-events: none;
  background: currentColor;
  opacity: 0.42;
}
.stops button:first-child::before,
.stops button:last-child::before,
.stops button[aria-pressed='true']::before {
  display: none;
}
.stops button:hover,
.stops button[aria-pressed='true'] {
  color: var(--vp-c-brand-1);
  font-weight: 650;
}
.controls {
  display: flex;
  gap: 6px;
  align-items: center;
  margin-top: 4px;
}
.time {
  margin-right: auto;
  font-variant-numeric: tabular-nums;
  font-size: 14px;
  color: var(--vp-c-text-1);
}
.time small {
  font-size: inherit;
  color: var(--vp-c-text-2);
}
.controls button:hover,
.controls button[aria-pressed='true'] {
  background: var(--panel);
}
.controls button[aria-pressed='true'] {
  box-shadow: inset 0 0 0 1px var(--vp-c-brand-1);
}
.controls .play {
  background: var(--vp-c-brand-1);
  color: var(--paper);
  padding: 0 14px;
}
.controls .play:hover {
  background: var(--vp-c-brand-1);
  opacity: 0.89;
}
@container (max-width:530px) {
  .stage {
    aspect-ratio: 1.42;
  }
  .controls {
    gap: 2px;
    font-size: 13px;
  }
  .controls button {
    gap: 4px;
    padding: 0 8px;
  }
  .time {
    font-size: 13px;
  }
}
@container (max-width:345px) {
  .time small {
    display: none;
  }
  .controls button {
    padding: 0 6px;
  }
}
@media (forced-colors: active) {
  input,
  input::-webkit-slider-thumb {
    appearance: auto;
  }
}
</style>
