<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { MoveHorizontal, Smartphone } from '@lucide/vue'
import { createTilt } from './camera.mjs'

const props = defineProps({ camera: Object, active: Boolean })
const control = ref()
const orientation = window.DeviceOrientationEvent
const mode = ref(window.isSecureContext && orientation ? 'off' : 'swipe')
let drag, release

async function toggle() {
  if (mode.value !== 'off') {
    mode.value = 'off'
    props.camera.center()
    return
  }
  // iOS requires requestPermission in the click handler, before any await.
  mode.value = 'asking'
  try {
    const granted =
      !orientation.requestPermission || (await orientation.requestPermission()) === 'granted'
    mode.value = granted ? 'waiting' : 'swipe'
  } catch {
    mode.value = 'swipe'
  }
}

watch(
  () => props.active && ['waiting', 'on'].includes(mode.value),
  (listen, previous, cleanup) => {
    if (!listen) return
    const read = createTilt()
    const timeout = setTimeout(() => {
      mode.value = 'swipe'
      props.camera.center()
    }, 3000)
    function tilt(event) {
      const point = read(event, window.orientation ?? window.screen.orientation?.angle ?? 0)
      if (!point) return
      clearTimeout(timeout)
      mode.value = 'on'
      if (!drag) props.camera.aim(...point)
    }
    window.addEventListener('deviceorientation', tilt)
    cleanup(() => {
      clearTimeout(timeout)
      window.removeEventListener('deviceorientation', tilt)
    })
  }
)

onMounted(() => {
  const hero = control.value.closest('.hero')
  const events = new AbortController()
  const options = { signal: events.signal, passive: true }
  hero.addEventListener(
    'pointerdown',
    (e) => {
      if (
        !props.active ||
        !e.isPrimary ||
        e.pointerType !== 'touch' ||
        e.target.closest('button, a, dialog')
      )
        return
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY }
    },
    options
  )
  hero.addEventListener(
    'pointermove',
    (e) => {
      if (!props.active || drag?.id !== e.pointerId) return
      const dx = e.clientX - drag.x,
        dy = e.clientY - drag.y
      if (Math.abs(dx) < 5 || Math.abs(dx) < Math.abs(dy)) return
      props.camera.aim(0.5 - dx / Math.min(hero.clientWidth * 0.7, 300), 0.5)
    },
    options
  )
  function finish(e) {
    if (drag?.id !== e.pointerId) return
    drag = null
    props.camera.center()
  }
  hero.addEventListener('pointerup', finish, options)
  hero.addEventListener('pointercancel', finish, options)
  release = () => events.abort()
})
onUnmounted(() => release?.())
</script>

<template>
  <div ref="control" class="tilt" aria-live="polite">
    <span v-if="mode === 'swipe'"><MoveHorizontal />左右滑动</span>
    <button v-else type="button" :disabled="mode === 'asking'" @click="toggle">
      <Smartphone />
      {{ { off: '开启倾斜', asking: '等待授权', waiting: '等待感应', on: '关闭倾斜' }[mode] }}
    </button>
  </div>
</template>

<style scoped>
.tilt {
  border-radius: 24px;
  background: #06162ac9;
  color: white;
  font-size: 12px;
}
.tilt :is(button, span) {
  display: flex;
  align-items: center;
  gap: 5px;
  border-radius: inherit;
  border: 1px solid #fff5;
  padding-inline: 12px;
  height: 34px;
  font-size: inherit;
  color: inherit;
}
.tilt button:hover:not(:disabled) {
  color: var(--gold);
}
</style>
