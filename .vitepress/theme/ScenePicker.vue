<script setup>
import { inject, onUnmounted, ref } from 'vue'
import {
  Sun,
  Sunset,
  Moon,
  Images,
  Check,
  X,
  Shuffle,
  ArrowRight,
  BookOpen,
  ChevronDown
} from '@lucide/vue'
import { data as posts } from './posts.data.js'
import { scenes, intervals, posterImage, sceneImage, skyNames, seasonNames } from './scenes.mjs'

const {
  selected: current,
  rotation,
  preview,
  sky,
  skyLoading,
  season,
  chooseSeason,
  chooseSky,
  choose
} = inject('sceneSchedule')
const skyIcons = { day: Sun, dusk: Sunset, night: Moon }
const picker = ref()
const opened = ref(false)
const pending = ref('')
let request
const error = ref('')
const sceneNotes = posts.filter((post) => post.scene)

function open() {
  opened.value = true
  error.value = ''
  picker.value.showModal()
}
function cancel() {
  request = null
  opened.value = false
  pending.value = ''
}
onUnmounted(cancel)

async function prepare(id, quarter) {
  if (pending.value) return false
  error.value = ''
  const scene = id ?? current.value
  const next = quarter ?? season.value.id
  if (scene === current.value && next === season.value.id) return {}
  pending.value = scene === current.value ? 'season' : scene
  const image = new Image()
  request = image
  const phase = sky.value.phase
  image.src = posterImage(phase, scene, next)
  try {
    await image.decode()
    if (request !== image) return false
    // A clock boundary or a selection in another tab may have changed
    // the other settings while this request was in flight.
    if (
      phase !== sky.value.phase ||
      scene !== (id ?? current.value) ||
      next !== (quarter ?? season.value.id)
    ) {
      pending.value = ''
      return prepare(id, quarter)
    }
    return { image }
  } catch {
    if (request === image) error.value = '画面加载失败，请重试。'
    return false
  } finally {
    if (request === image) {
      request = null
      pending.value = ''
    }
  }
}

async function switchSeason(id) {
  const ready = await prepare(null, id || season.value.current)
  if (ready) chooseSeason(id, ready.image)
}

function shuffle() {
  const others = scenes.filter((item) => item.id !== current.value)
  load(others[Math.floor(Math.random() * others.length)].id, rotation.value)
}

async function load(id, hours = 0) {
  const ready = await prepare(id)
  if (!ready) return
  choose(id, hours, ready.image)
  picker.value.close()
}
</script>
<template>
  <button type="button" class="scenes" aria-haspopup="dialog" @click="open"><Images /> 换景</button>
  <dialog ref="picker" aria-labelledby="scene-title" @close="cancel" @click.self="picker.close()">
    <div class="gallery">
      <div class="heading">
        <h2 id="scene-title" tabindex="-1" autofocus>选择场景</h2>
        <button type="button" class="shuffle" :disabled="!!pending" @click="shuffle">
          <Shuffle /> 随机一张
        </button>
        <button type="button" aria-label="关闭" @click="picker.close()"><X /></button>
      </div>
      <div class="light" role="group" aria-label="场景光照">
        <button
          v-for="(name, phase) in skyNames"
          :key="phase"
          type="button"
          :aria-pressed="sky.phase === phase"
          :aria-busy="skyLoading && sky.phase === phase"
          :disabled="!!pending"
          @click="chooseSky(phase)"
        >
          <component :is="skyIcons[phase]" />{{ name }}
        </button>
      </div>
      <div
        v-if="opened"
        class="seasons"
        role="group"
        aria-label="季节"
        :aria-busy="pending === 'season'"
      >
        <button
          type="button"
          :aria-pressed="season.auto"
          :disabled="!!pending"
          @click="switchSeason(null)"
        >
          自动 · {{ seasonNames[season.current] }}
        </button>
        <button
          v-for="(name, id) in seasonNames"
          :key="id"
          type="button"
          :aria-pressed="!season.auto && season.id === id"
          :disabled="!!pending"
          @click="switchSeason(id)"
        >
          {{ name }}
        </button>
      </div>
      <div v-if="opened" class="choices" :aria-busy="!!pending">
        <button
          v-for="item in scenes"
          :key="item.id"
          type="button"
          :data-choice="item.id"
          :disabled="!!pending"
          :aria-pressed="current === item.id"
          @click="load(item.id)"
        >
          <img
            :src="sceneImage(sky.phase, item.id, true, season.id)"
            alt=""
            width="480"
            height="240"
          />
          <span>{{ item.title }} <Check v-if="current === item.id" /></span>
          <small>{{ pending === item.id ? '加载中…' : item.medium }}</small>
        </button>
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <div v-if="sceneNotes.length" class="making-notes">
        <a
          v-for="note in sceneNotes"
          :key="note.url"
          class="making"
          :href="note.url"
          @click="picker.close()"
        >
          <BookOpen :size="16" />
          <span>{{ scenes.find((s) => s.id === note.scene)?.title }}</span>
          {{ note.title }}
          <ArrowRight :size="15" />
        </a>
      </div>
      <div class="settings">
        <label for="rotation">
          <span
            >定时换景<small>{{
              preview ? '预览中，点图可固定' : '点选图片可固定场景'
            }}</small></span
          >
          <select
            id="rotation"
            :disabled="!!pending"
            :value="rotation"
            @change="choose(current, Number($event.target.value))"
          >
            <option value="0">不轮换</option>
            <option v-for="hours in intervals" :key="hours" :value="hours">
              {{ hours === 168 ? '每 7 天' : '每 ' + hours + ' 小时' }}
            </option>
          </select>
          <ChevronDown aria-hidden="true" />
        </label>
        <label for="sky-mode">
          <span>
            光照模式
            <small v-if="sky.preview">预览{{ skyNames[sky.phase] }}，不影响偏好</small>
            <small v-else-if="sky.mode === 'clock'">随昼夜自动切换</small>
            <small v-else-if="sky.mode === 'tab'">关闭标签页后恢复自动</small>
            <small v-else-if="sky.mode === 'until'">
              {{ String(new Date(sky.until).getHours()).padStart(2, '0') }}:00 恢复自动
            </small>
            <small v-else>下次打开仍是{{ skyNames[sky.phase] }}</small>
          </span>
          <select
            id="sky-mode"
            :disabled="!!pending"
            :value="sky.preview ? 'preview' : sky.mode"
            @change="chooseSky(sky.phase, $event.target.value)"
          >
            <option v-if="sky.preview" disabled value="preview">链接预览</option>
            <option value="clock">跟随当地时间</option>
            <option value="tab">仅当前标签页</option>
            <option value="until">到下个时段</option>
            <option value="fixed">始终固定</option>
          </select>
          <ChevronDown aria-hidden="true" />
        </label>
      </div>
    </div>
  </dialog>
</template>
<style scoped>
dialog {
  inset: 0;
  margin: auto;
  width: min(92%, 760px);
  max-height: 90dvh;
}
.gallery {
  padding: clamp(14px, 4vw, 24px);
}
.heading,
.choices span {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.heading {
  margin-bottom: 16px;
}
.heading h2 {
  font-size: 19px;
  font-weight: 650;
  margin-right: auto;
  outline: none;
}
.heading button:not(.shuffle) {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
}
.shuffle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-right: 12px;
  font-size: 14px;
  min-height: 34px;
  color: var(--vp-c-brand-1);
}
.making-notes {
  margin: 12px 0 -6px;
}
.making {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  color: var(--vp-c-brand-1);
  font-size: 14px;
  flex-wrap: wrap;
}
.making span {
  flex-shrink: 0;
  color: var(--vp-c-text-2);
  font-size: 12px;
  margin-right: 5px;
}
.making svg:last-child {
  margin-left: auto;
}
.making:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
}
@media (max-width: 380px) {
  .making {
    font-size: 13px;
    gap: 4px;
  }
  .making svg:first-child {
    display: none;
  }
}
.settings {
  display: grid;
  gap: 14px;
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--vp-c-divider);
}
.settings label {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 550;
}
.settings small {
  display: block;
  font-size: 12px;
  font-weight: 400;
  margin-top: 3px;
  color: var(--vp-c-text-2);
}
select {
  appearance: none;
  flex: none;
  width: 8.9em;
  border: 1px solid var(--vp-c-divider);
  background: var(--panel);
  color: var(--vp-c-text-1);
  border-radius: 8px;
  padding: 6px 28px 6px 10px;
  min-height: 40px;
  font: inherit;
  cursor: pointer;
}
select + svg {
  position: absolute;
  right: 9px;
  width: 15px;
  color: var(--vp-c-text-2);
  pointer-events: none;
}
select:focus-visible {
  outline: 3px solid #78a8fc;
  outline-offset: 3px;
}
.light {
  display: flex;
  gap: 3px;
  padding: 3px;
  background: var(--panel);
  border-radius: 10px;
}
.seasons {
  display: flex;
  gap: 4px;
  margin: 7px 0 12px;
  align-items: center;
  font-size: 14px;
}
.seasons button {
  min-height: 36px;
  flex: 1;
  position: relative;
  color: var(--vp-c-text-2);
}
.seasons[aria-busy='true'] button {
  cursor: progress;
  opacity: 0.65;
}
.seasons button:first-child {
  flex: 1.6;
  min-width: 76px;
}
.seasons button:is([aria-pressed='true'], :hover) {
  color: var(--vp-c-brand-1);
  font-weight: 600;
}
.seasons button[aria-pressed='true']::after {
  content: '';
  position: absolute;
  inset: auto 0 0;
  margin: auto;
  width: 18px;
  height: 2px;
  border-radius: 2px;
  background: currentColor;
}
.light button {
  flex: 1;
  min-height: 36px;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 7px;
  font-size: 14px;
  color: var(--vp-c-text-2);
  border-radius: 8px;
}
.light button:is([aria-pressed='true'], :hover) {
  color: var(--vp-c-brand-1);
}
.light button[aria-pressed='true'] {
  background: var(--paper);
  box-shadow: 0 1px 4px #40212e1a;
  font-weight: 600;
}
.choices {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(10px, 2.5vw, 16px);
}
.choices button {
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  text-align: left;
  overflow: hidden;
  background: var(--paper);
  padding-bottom: 10px;
}
@media (max-width: 620px) {
  .choices {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.choices button[aria-pressed='true'],
.choices button:hover {
  color: var(--vp-c-brand-1);
  border-color: currentColor;
  background: var(--panel);
}
.choices button[aria-pressed='true'] {
  box-shadow: 0 0 0 1px currentColor;
}
.choices img {
  width: 100%;
  height: auto;
}
.choices span {
  margin: 9px 12px 2px;
  font-size: 15px;
  font-weight: 600;
}
.choices small {
  margin: 0 12px;
  color: var(--vp-c-text-2);
  font-size: 12px;
}
</style>
