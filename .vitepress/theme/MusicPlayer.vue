<script setup>
import { ref, shallowRef, computed, onMounted, onBeforeUnmount } from 'vue'
import { Play, Pause, Repeat } from '@lucide/vue'
import tracks from '../../scripts/tracks.json'

const waveforms = import.meta.glob('./waveforms/*.json', { eager: true, import: 'default' })
const selected = shallowRef(tracks[0])
const source = computed(() => '/music/' + selected.value.id + '.mp3')
const duration = computed(() => selected.value.duration)

const audio = ref()
const wave = ref()
const playing = ref(false)
const loop = ref(false)
const elapsed = ref(0)
const status = ref('')
const width = ref(400)
const clock = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')

// Normalized RMS of the master in 768 windows. No audio fetch or decoder for the preview.
const waveform = computed(() => waveforms['./waveforms/' + selected.value.id + '.json'])
const bars = computed(() =>
  Math.max(1, Math.min(waveform.value.length, Math.floor(width.value / 4)))
)
const path = computed(() => {
  const levels = waveform.value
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
  const requested = new URLSearchParams(location.search).get('track')
  selected.value = tracks.find((track) => track.id === requested) ?? tracks[0]
  document.addEventListener('keydown', shortcut)
  audio.value.volume = 0.46
  observer = new ResizeObserver(([entry]) => {
    width.value = entry.contentRect.width
  })
  observer.observe(wave.value)
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', shortcut)
  observer?.disconnect()
  audio.value.pause()
})

function selectTrack(track) {
  if (track === selected.value) return
  const a = audio.value
  const resume = !a.paused && !a.error
  selected.value = track
  elapsed.value = startAt = 0
  status.value = ''
  const url = new URL(location.href)
  url.searchParams.set('track', track.id)
  history.replaceState(history.state, '', url)
  // Keep the same audio element and the user's play gesture on mobile.
  if (resume) play()
  else if (a.hasAttribute('src')) {
    a.removeAttribute('src')
    a.load()
  }
}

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

function toggle() {
  const a = audio.value
  if (!a.paused && !a.error) a.pause()
  else play()
}

async function play() {
  const a = audio.value
  const track = selected.value
  status.value = ''
  if (a.getAttribute('src') !== source.value || a.error) a.src = source.value
  try {
    await a.play()
  } catch (err) {
    if (err.name !== 'AbortError' && track === selected.value) error()
  }
}
</script>

<template>
  <div class="tracks" role="group" aria-label="选择试听曲目">
    <button
      v-for="(track, index) in tracks"
      :key="track.id"
      :value="track.id"
      :aria-pressed="track === selected"
      @click="selectTrack(track)"
    >
      <span aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</span>{{ track.title }}
    </button>
  </div>
  <section class="player" aria-labelledby="song">
    <audio
      ref="audio"
      :data-src="source"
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
      <h1 id="song" aria-live="polite">{{ selected.title }}</h1>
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
.tracks {
  display: flex;
  flex-wrap: wrap;
  gap: 0 26px;
  margin-top: 16px;
  border-bottom: 1px solid var(--vp-c-divider);
}
.tracks button {
  position: relative;
  padding: 0 2px;
  gap: 10px;
  color: var(--vp-c-text-2);
  font-size: 14px;
  letter-spacing: 0.035em;
}
.tracks span {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.tracks button[aria-pressed='true'] {
  color: var(--vp-c-brand-1);
  font-weight: 600;
}
.tracks button[aria-pressed='true']::after {
  content: '';
  position: absolute;
  inset: auto 0 -1px;
  height: 2px;
  background: currentColor;
}
.player {
  position: relative;
  --button: #133e68;
  --line: #1f55a3;
  --quiet: #798faa;
  display: grid;
  align-items: center;
  grid-template-columns: 56px auto 1fr auto;
  gap: 20px;
  padding: 26px 0;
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
  .tracks {
    margin-top: 8px;
    column-gap: 22px;
  }
  .player {
    grid-template-columns: 50px 1fr auto;
    grid-template-rows: auto auto;
    gap: 15px;
    padding: 20px 0 21px;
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
