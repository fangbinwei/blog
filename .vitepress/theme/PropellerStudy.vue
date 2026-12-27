<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useData, withBase } from 'vitepress'
import { Moon, Pause, Play, RotateCcw, SquareDashed, Sun } from '@lucide/vue'

const { isDark } = useData()
const stage = ref()
const night = ref(false)
const paused = ref(true)
const marked = ref(false)
const yaw = ref(0)
const visible = ref(false)
const status = ref('idle')
const loaded = ref()

function layer(width, height) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  return canvas.getContext('2d')
}

// Both views use the same pose and the same 96 transparent blade frames.
// Only the first view carries a rectangle of cloud along with the shaft.
function compose(sky, hull, prop, dark) {
  const views = [...stage.value.querySelectorAll('canvas')].map((el) =>
    el.getContext('2d', { alpha: false })
  )
  const ship = layer(1450, 820)
  ship.drawImage(hull, -100, -250)
  let prior
  return (t) => {
    const x = yaw.value / 100
    // The atlas repeats every quarter turn. Pick one frame to keep tips sharp.
    const index = Math.round(96 * (3.13 * t + 0.086 * Math.sin(1.4 * t))) % 96
    if (index !== prior) {
      ship.clearRect(782, 176, 288, 468)
      ship.drawImage(
        prop,
        288 * (index % 12),
        468 * Math.floor(index / 12),
        288,
        468,
        782,
        176,
        288,
        468
      )
      prior = index
    }
    const pitch = 0.009 * Math.sin(0.81 * t - 0.78) + 0.003 * Math.sin(1.41 * t)
    const swell = 6.65 * Math.sin(0.81 * t) + 1.65 * Math.sin(1.41 * t)
    const px = 657 + 10.5 * Math.sin(0.44 * t) - 108 * x
    const py = 324 + 3 * swell + 6 * Math.sin(0.81 * t - 0.78)
    views.forEach((ctx, i) => {
      ctx.setTransform(ctx.canvas.width / 1116, 0, 0, ctx.canvas.height / 648, 0, 0)
      ctx.imageSmoothingQuality = 'high'
      ctx.drawImage(sky, -375 - 10.2 * x, -336)
      ctx.translate(px, py)
      ctx.rotate(pitch)
      if (i === 0) ctx.drawImage(sky, 882, 426, 288, 468, -150, -234, 288, 468)
      ctx.drawImage(ship.canvas, -932, -410)
      if (i === 0 && marked.value) {
        ctx.strokeStyle = dark ? '#fff1b6' : '#73340e'
        // Keep the seam itself visible. Mark just outside the four corners.
        ctx.lineWidth = 4
        ctx.beginPath()
        for (const dx of [-1, 1]) {
          for (const dy of [-1, 1]) {
            const x = -6 + dx * 151,
              y = dy * 241
            ctx.moveTo(x - dx * 34, y)
            ctx.lineTo(x, y)
            ctx.lineTo(x, y - dy * 34)
          }
        }
        ctx.stroke()
      }
    })
  }
}

let draw,
  request = 0,
  frame,
  last,
  time = 0
function tick(now) {
  const dt = now - last
  if (dt >= 15) {
    time += Math.min(dt, 65) / 1000
    draw(time)
    last = now
  }
  frame = requestAnimationFrame(tick)
}
function sync() {
  cancelAnimationFrame(frame)
  if (!visible.value || document.hidden) return
  if (loaded.value !== night.value) {
    if (status.value === 'idle') load()
    return
  }
  draw(time)
  if (!paused.value) {
    last = performance.now()
    frame = requestAnimationFrame(tick)
  }
}

async function load() {
  const token = ++request
  const dark = night.value
  status.value = 'loading'
  try {
    const images = await Promise.all(
      ['sky', 'hull', 'prop'].map(async (name) => {
        const image = new Image()
        image.src = withBase('/notes/air/' + (dark ? 'night' : 'day') + '-' + name + '.webp')
        await image.decode()
        return image
      })
    )
    if (token !== request) return
    draw = compose(...images, dark)
    loaded.value = dark
    status.value = 'ready'
    sync()
  } catch {
    if (token === request) status.value = 'error'
  }
}

let observer, size, motion
function resize() {
  if (!stage.value) return
  for (const canvas of stage.value.querySelectorAll('canvas')) {
    const scale = Math.min(1, (canvas.clientWidth * devicePixelRatio) / 1116)
    canvas.width = Math.round(1116 * scale)
    canvas.height = Math.round(648 * scale)
  }
  if (visible.value) draw?.(time)
}
function preference() {
  paused.value = motion.matches
}
onMounted(() => {
  night.value = isDark.value
  motion = matchMedia('(prefers-reduced-motion: reduce)')
  preference()
  motion.addEventListener('change', preference)
  document.addEventListener('visibilitychange', sync)
  if ('ResizeObserver' in window) {
    size = new ResizeObserver(resize)
    size.observe(stage.value)
  }
  if ('IntersectionObserver' in window) {
    observer = new IntersectionObserver(([entry]) => {
      visible.value = entry.isIntersecting
    })
    observer.observe(stage.value)
  } else visible.value = true
})
watch(isDark, (dark) => {
  night.value = dark
})
// A second toggle may return to the displayed light before decode completes.
watch(night, (dark) => {
  ++request
  status.value = dark === loaded.value ? 'ready' : 'idle'
})
watch([visible, paused, night], sync)
watch([yaw, marked], () => draw?.(time))
onUnmounted(() => {
  ++request
  cancelAnimationFrame(frame)
  observer?.disconnect()
  size?.disconnect()
  motion.removeEventListener('change', preference)
  document.removeEventListener('visibilitychange', sync)
})

let drag
function grab(e) {
  if (!e.isPrimary || e.button !== 0) return
  drag = { id: e.pointerId, at: e.clientX, yaw: yaw.value }
  e.currentTarget.setPointerCapture(e.pointerId)
}
function pan(e) {
  if (drag?.id !== e.pointerId) return
  const travel = (400 * (e.clientX - drag.at)) / e.currentTarget.clientWidth
  yaw.value = Math.max(-100, Math.min(100, Math.round(drag.yaw - travel)))
}
</script>

<template>
  <div class="prop-study" role="group" aria-label="对比飞艇螺旋桨的两种合成方式">
    <div class="study-layout">
      <div ref="stage" class="views">
        <div v-for="(label, i) in ['初稿模拟', '定稿']" :key="label" class="view">
          <canvas
            width="1116"
            height="648"
            role="img"
            :aria-label="i ? '定稿，透过桨叶可以看到远云' : '初稿模拟，一块云跟随桨叶移动'"
            @pointerdown="grab"
            @pointermove="pan"
            @lostpointercapture="drag = null"
          />
          <span>{{ label }}</span>
        </div>
        <div
          v-if="status !== 'ready'"
          class="notice"
          :class="{ pending: loaded != null && status === 'loading' }"
          role="status"
        >
          <template v-if="status === 'error'">
            特写加载失败<button type="button" @click="load">重试</button>
          </template>
          <template v-else>正在加载{{ night ? '夜景' : '日景' }}特写…</template>
        </div>
      </div>
      <div class="controls">
        <div class="camera">
          <label
            >移动镜头<input
              v-model.number="yaw"
              type="range"
              min="-100"
              max="100"
              :style="{ '--camera': (yaw + 100) / 2 + '%' }"
              :aria-valuetext="
                yaw === 0 ? '正中' : (yaw < 0 ? '向左 ' : '向右 ') + Math.abs(yaw) + '%'
              "
          /></label>
          <button type="button" @click="yaw = 0"><RotateCcw />回正</button>
        </div>
        <div class="options">
          <button type="button" :aria-pressed="marked" @click="marked = !marked">
            <SquareDashed />{{ marked ? '隐藏边界' : '标出边界' }}
          </button>
          <button type="button" @click="night = !night">
            <Sun v-if="night" /><Moon v-else />{{ night ? '看日景' : '看夜景' }}
          </button>
          <button type="button" @click="paused = !paused">
            <Play v-if="paused" /><Pause v-else />{{ paused ? '播放' : '暂停' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.prop-study {
  margin-block: 26px;
  container-type: inline-size;
  font-size: 14px;
}
.views {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  position: relative;
}
.view {
  position: relative;
  min-width: 0;
  background: var(--panel);
  border-radius: 12px;
  overflow: hidden;
}
canvas {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 1116 / 648;
  cursor: grab;
  touch-action: pan-y pinch-zoom;
  user-select: none;
}
canvas:active {
  cursor: grabbing;
}
.view span {
  position: absolute;
  right: 12px;
  bottom: 11px;
  color: #fff;
  background: #101c2eb8;
  line-height: 1.8;
  padding: 1px 10px;
  border-radius: 20px;
  font-size: 12px;
  pointer-events: none;
}
.notice {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  background: color-mix(in srgb, var(--panel) 86%, transparent);
  color: var(--vp-c-text-2);
}
.pending {
  animation: waiting 0.15s ease 0.3s backwards;
}
@keyframes waiting {
  from {
    opacity: 0;
  }
}
.controls,
.camera,
.options,
label,
button {
  display: flex;
  align-items: center;
  gap: 10px;
}
.controls {
  margin-top: 10px;
  gap: 20px;
}
.camera,
label {
  min-width: 0;
  flex: 1;
  white-space: nowrap;
}
input {
  min-width: 0;
  flex: 1;
  height: 42px;
  cursor: ew-resize;
  --rail: color-mix(in srgb, var(--horizon-ink) 40%, var(--paper));
  appearance: none;
  border-radius: 0;
  background:
    linear-gradient(var(--horizon-ink) 0 0) center / 1px 12px no-repeat,
    linear-gradient(
        to right,
        var(--rail) min(50%, var(--camera)),
        var(--vp-c-brand-1) 0 max(50%, var(--camera)),
        var(--rail) 0
      )
      center / calc(100% - 18px) 3px no-repeat;
}
input::-webkit-slider-thumb {
  appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid var(--paper);
  background: var(--vp-c-brand-1);
}
input::-moz-range-thumb {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 2px solid var(--paper);
  background: var(--vp-c-brand-1);
}
@media (forced-colors: active) {
  input,
  input::-webkit-slider-thumb {
    appearance: auto;
  }
}
button {
  min-height: 40px;
  gap: 5px;
  padding: 0 8px;
  border-radius: 8px;
  color: var(--vp-c-brand-1);
  font-weight: 550;
  white-space: nowrap;
}
button:hover {
  background: var(--panel);
}
button[aria-pressed='true'] {
  background: color-mix(in srgb, var(--vp-c-brand-1) 13%, var(--paper));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--vp-c-brand-1) 26%, transparent);
}
.options {
  gap: 4px;
}
@container (max-width:590px) {
  .study-layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 8px;
  }
  .controls {
    display: contents;
  }
  .camera {
    grid-row: 1;
  }
  .options {
    justify-content: space-between;
  }
  .views {
    grid-template-columns: 1fr;
  }
  .options button {
    padding: 0 10px;
  }
  .options button:not([aria-pressed='true']) {
    background: var(--panel);
  }
}
@container (max-width:310px) {
  .controls {
    font-size: 13px;
  }
  .options button {
    padding: 0 7px;
  }
}
</style>
