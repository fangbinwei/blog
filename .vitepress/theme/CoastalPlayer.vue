<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { Play, Pause, Repeat } from '@lucide/vue'
import levels from './coastal-dusk.json'

const audio = ref()
const wave = ref()
const playing = ref(false)
const loop = ref(false)
const elapsed = ref(0)
const duration = 72
const status = ref('')
const bars = ref(100)
const clock = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')

// Normalized RMS of the master in 768 windows. No audio fetch or decoder for the preview.
const path = computed(() => {
  const step = levels.length / bars.value
  return Array.from({ length: bars.value }, (_, i) => {
    const peak = Math.max(...levels.slice(Math.floor(i * step), Math.floor((i + 1) * step)))
    const h = 1 + peak * 0.21
    return 'M' + (4 * i + 2) + ' ' + (28 - h) + 'v' + 2 * h
  }).join('')
})

let observer,
  startAt = 0
function shortcut(event) {
  if (event.code !== 'Space' || event.target !== document.body || event.repeat) return
  event.preventDefault()
  toggle()
}

onMounted(() => {
  document.addEventListener('keydown', shortcut)
  audio.value.volume = 0.46
  observer = new ResizeObserver(([entry]) => {
    bars.value = Math.max(1, Math.min(levels.length, Math.floor(entry.contentRect.width / 4)))
  })
  observer.observe(wave.value)
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', shortcut)
  observer?.disconnect()
  audio.value.pause()
})

function seek(e) {
  elapsed.value = Number(e.target.value)
  if (audio.value.readyState) audio.value.currentTime = elapsed.value
  else startAt = elapsed.value
}

function ready(e) {
  if (startAt) e.target.currentTime = startAt
  startAt = 0
}

function error() {
  playing.value = false
  status.value = '暂时无法播放，请检查网络后重试。'
}

function pause() {
  playing.value = false
  if (!audio.value?.error) status.value = ''
}

async function toggle() {
  const a = audio.value
  if (!a.paused && !a.error) {
    a.pause()
    return
  }
  status.value = ''
  if (!a.src || a.error) a.src = a.dataset.src
  try {
    await a.play()
  } catch (err) {
    if (err.name !== 'AbortError') error()
  }
}
</script>

<template>
  <section class="player" aria-labelledby="song">
    <audio
      ref="audio"
      data-src="/music/coastal-dusk.mp3"
      preload="none"
      playsinline
      :loop="loop"
      @loadedmetadata="ready"
      @play="playing = true"
      @pause="pause"
      @playing="status = ''"
      @waiting="!$event.target.paused && (status = '正在缓冲…')"
      @error="error"
      @timeupdate="elapsed = Math.min(duration, $event.target.currentTime)"
    />
    <button id="play" :aria-label="playing ? '暂停' : '播放'" @click="toggle">
      <Pause v-if="playing" /><Play v-else />
    </button>
    <div>
      <h1 id="song">潮汐之间</h1>
      <div class="time">{{ clock(elapsed) }} <i aria-hidden="true">/</i> {{ clock(duration) }}</div>
    </div>
    <div ref="wave" id="wave" :style="{ '--progress': (100 * elapsed) / duration + '%' }">
      <svg :viewBox="'0 0 ' + bars * 4 + ' 56'" preserveAspectRatio="none" aria-hidden="true">
        <path :d="path" />
        <path :d="path" class="played" />
      </svg>
      <input
        aria-label="播放进度"
        :aria-valuetext="clock(elapsed) + ' / ' + clock(duration)"
        id="seek"
        type="range"
        min="0"
        :max="duration"
        step="0.1"
        :value="elapsed"
        @input="seek"
      />
    </div>
    <button
      id="repeat"
      :aria-pressed="loop"
      :title="loop ? '关闭单曲循环' : '开启单曲循环'"
      @click="loop = !loop"
    >
      <Repeat />循环
    </button>
    <p id="status" role="status">{{ status }}</p>
  </section>
</template>

<style scoped>
.player {
  position: relative;
  --button: #133e68;
  --line: #1f55a3;
  --quiet: #798faa;
  display: grid;
  align-items: center;
  grid-template-columns: 56px auto 1fr auto;
  gap: 20px;
  padding: clamp(30px, 4.5vh, 48px) 0;
}
.dark .player {
  --button: #afd1ff;
  --line: #a8ceff;
  --quiet: #617c9d;
}
button {
  min-height: 44px;
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  user-select: none;
}
#play {
  background: var(--button);
  color: var(--paper);
  height: 56px;
  border-radius: 50%;
  transition:
    background 0.25s,
    transform 0.25s;
}
#play svg {
  width: 23px;
  height: 23px;
  fill: currentColor;
  stroke-width: 1.3;
}
#play .lucide-play {
  margin-left: 3px;
}
#play:active {
  transform: scale(0.96);
}
h1 {
  letter-spacing: 0.08em;
  font-size: 21px;
  font-weight: 620;
  line-height: 1.4;
}
.time {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  color: var(--vp-c-text-2);
  margin-top: 4px;
  letter-spacing: 0.025em;
  font-weight: 500;
}
.time i {
  font-style: normal;
  opacity: 0.65;
}
#wave {
  position: relative;
  min-width: 0;
  height: 56px;
  margin-inline: 12px;
}
#wave svg,
#seek {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}
#wave svg {
  stroke: var(--quiet);
  stroke-width: 2.25;
  stroke-linecap: round;
}
.played {
  stroke: var(--line);
  clip-path: inset(0 calc(100% - var(--progress)) 0 0);
}
#wave::after {
  content: '';
  position: absolute;
  top: 7%;
  bottom: 7%;
  left: var(--progress);
  width: 2px;
  background: var(--line);
  border-radius: 2px;
  pointer-events: none;
}
#seek {
  appearance: none;
  cursor: pointer;
  touch-action: pan-y;
  opacity: 0;
  margin: 0;
}
#seek::-webkit-slider-thumb {
  appearance: none;
  width: 1px;
  height: 100%;
}
#seek::-moz-range-thumb {
  width: 1px;
  height: 100%;
  border: 0;
}
#wave:has(:focus-visible) {
  outline: 2px solid var(--line);
  outline-offset: 4px;
}
#repeat {
  min-width: 52px;
  color: var(--vp-c-text-2);
  position: relative;
  font-size: 14px;
  font-weight: 500;
}
#repeat[aria-pressed='true'] {
  color: var(--line);
}
#repeat[aria-pressed='true']:after {
  content: '';
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: currentColor;
  position: absolute;
  bottom: 1px;
}
#status {
  position: absolute;
  inset: auto 0 2px;
  color: var(--vp-c-text-2);
  font-size: 13px;
  line-height: 18px;
}
@media (hover: hover) {
  #repeat:hover {
    color: var(--line);
  }
  #play:hover {
    background: var(--line);
    transform: scale(1.045);
  }
}
@media (max-width: 680px) {
  .player {
    grid-template-columns: 50px 1fr auto;
    grid-template-rows: auto auto;
    gap: 15px;
    padding: 28px 0 21px;
  }
  #play {
    height: 50px;
  }
  h1 {
    font-size: 19px;
  }
  #wave {
    grid-column: 1/-1;
    grid-row: 2;
    margin: 0;
    height: 48px;
  }
}
@media (prefers-reduced-motion: reduce) {
  #play {
    transition: none;
  }
}
</style>
