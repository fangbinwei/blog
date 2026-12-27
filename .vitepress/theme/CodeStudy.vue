<script setup>
import { computed, onMounted, onUnmounted, ref, useId } from 'vue'
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from '@lucide/vue'
import { callbacks, classCases, classSteps, hookCases, hookSteps } from './codeStudy.mjs'

const props = defineProps({ kind: { type: String, required: true } })
const isVue = props.kind === 'vue'
const questionId = useId()
const modes = isVue ? classCases : hookCases
const columns = isVue
  ? ['data.cls', 'Watcher', 'vnode', 'DOM']
  : [...callbacks.map((c) => c.name + '(x) = x' + c.op), '返回值']
const mode = ref(0)
const choice = computed(() => modes[mode.value])
const steps = computed(() =>
  isVue ? classSteps(choice.value.writes) : hookSteps(choice.value.method)
)
const position = ref(0)
const last = computed(() => steps.value.length - 1)
const frame = computed(() => steps.value[position.value])
const playing = ref(false)
const root = ref()
let timer, observer

function pause() {
  clearTimeout(timer)
  playing.value = false
}
function seek(index) {
  pause()
  position.value = index
}
function select(index) {
  if (index === mode.value) return
  const finished = position.value === last.value
  mode.value = index
  seek(finished ? last.value : Math.min(position.value, last.value))
}
function advance() {
  position.value++
  if (position.value >= last.value) pause()
  else timer = setTimeout(advance, 2100)
}
function toggle() {
  if (playing.value) return pause()
  playing.value = true
  if (position.value === last.value) {
    position.value = 0
    timer = setTimeout(advance, 1200)
  } else advance()
}
function background() {
  if (document.hidden) pause()
}
onMounted(() => {
  document.addEventListener('visibilitychange', background)
  if (window.IntersectionObserver) {
    observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) pause()
    })
    observer.observe(root.value)
  }
})
onUnmounted(() => {
  pause()
  observer?.disconnect()
  document.removeEventListener('visibilitychange', background)
})
</script>

<template>
  <div ref="root" class="live-demo code-study" role="group" :aria-labelledby="questionId">
    <strong class="question" :id="questionId"><slot /></strong>
    <div class="subtitle">
      {{
        isVue
          ? 'Vue 2.6 默认异步更新的简化模拟。在同一 tick 内给 cls 赋值两次。'
          : 'Tapable 0.2.8 同步调用示例。箭头左侧是入参，右侧是返回值。'
      }}
    </div>
    <div class="options" role="group" :aria-label="isVue ? '赋值方式' : '调用方式'">
      <button
        v-for="(item, i) in modes"
        :key="item.label"
        type="button"
        :aria-pressed="mode === i"
        @click="select(i)"
      >
        {{ item.label }}
      </button>
    </div>
    <div class="tracer">
      <div class="source">
        <template v-if="isVue">
          <span :class="{ writing: position === 1 }"
            >vm.cls = <b>'{{ choice.writes[0] }}'</b></span
          >
          <ChevronRight aria-hidden="true" />
          <span :class="{ writing: position === 2 }"
            >vm.cls = <b>'{{ choice.writes[1] }}'</b></span
          >
        </template>
        <span v-else>{{ choice.method }}(<b>'build'</b>, 2)</span>
      </div>
      <div class="states" :class="{ hooks: !isVue }">
        <div
          v-for="(key, i) in columns"
          :key="key"
          class="cell"
          :class="{ current: frame.active.includes(i) }"
        >
          <span>{{ key }}</span>
          <b :class="{ missing: frame.values[i] === '跳过' }">{{ frame.values[i] }}</b>
        </div>
      </div>
    </div>
    <div class="explain" aria-live="polite" aria-atomic="true">
      <span class="count">{{ position + 1 }} / {{ steps.length }}</span>
      <b>{{ frame.label }}</b>
      <div>{{ frame.note }}</div>
    </div>
    <div class="controls">
      <button type="button" :disabled="position === 0" @click="seek(position - 1)">
        <ChevronLeft />上一步
      </button>
      <button type="button" :disabled="position === last" @click="seek(position + 1)">
        下一步<ChevronRight />
      </button>
      <button type="button" class="play" @click="toggle">
        <Pause v-if="playing" /><RotateCcw v-else-if="position === last" /><Play v-else />
        {{ playing ? '暂停' : position === last ? '重播' : '播放' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.code-study {
  container-type: inline-size;
  border-radius: 16px;
  padding: clamp(14px, 3.2vw, 24px);
  border: 1px solid var(--vp-c-divider);
  font-size: 14px;
  line-height: 1.65;
  --soft: color-mix(in srgb, var(--vp-c-brand-1) 10%, var(--paper));
}
.question {
  display: block;
  font-size: 18px;
  font-weight: 650;
  line-height: 1.5;
  text-wrap: balance;
}
.subtitle {
  font-size: 13px;
  margin-top: 5px;
  color: var(--vp-c-text-2);
  text-wrap: pretty;
}
.options,
.controls,
button {
  display: flex;
  align-items: center;
  gap: 5px;
}
.options {
  margin: 15px 0 12px;
}
.options button {
  transition: none;
}
button {
  font-weight: 560;
  justify-content: center;
  border-radius: 8px;
  min-height: 38px;
  padding-inline: 13px;
}
button:hover:not(:disabled):not([aria-pressed='true']) {
  background: var(--paper);
}
.options button[aria-pressed='true'],
.play {
  background: var(--vp-c-brand-1);
  color: var(--paper);
}
.tracer {
  background: var(--paper);
  border-radius: 11px;
  overflow: hidden;
}
.source,
.cell b {
  font: 14px/1.6 var(--vp-font-family-mono);
}
.source {
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid var(--vp-c-divider);
  gap: 12px;
  padding: 11px 4px;
  text-align: center;
}
.source svg {
  color: var(--vp-c-text-2);
}
.source span {
  border-radius: 5px;
  padding: 2px 7px;
  white-space: nowrap;
}
.source .writing {
  background: var(--soft);
}
.source b {
  color: var(--vp-c-brand-1);
  font-weight: 600;
}
.states {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
}
.cell {
  padding: 13px 0 14px;
  display: grid;
  text-align: center;
  gap: 4px;
  white-space: nowrap;
}
.cell + .cell {
  border-left: 1px solid var(--vp-c-divider);
}
.cell span {
  font-size: 12px;
  color: var(--vp-c-text-2);
}
.hooks .cell span {
  font-variant-numeric: tabular-nums;
}
.cell b {
  font-weight: 600;
}
.missing {
  color: var(--vp-c-text-2);
}
.current {
  background: var(--soft);
  color: var(--vp-c-brand-1);
  box-shadow: inset 0 -2px var(--vp-c-brand-1);
}
.explain {
  margin: 17px 0 13px;
  min-height: 3.5em;
}
.count {
  color: var(--vp-c-text-2);
  margin-right: 10px;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
}
.explain b {
  font-weight: 650;
}
.explain div {
  margin-top: 3px;
  color: var(--vp-c-text-2);
  text-wrap: pretty;
}
.controls button:not(.play) {
  border: 1px solid var(--vp-c-divider);
}
.play {
  margin-left: auto;
  min-width: 86px;
}
@container (max-width: 505px) {
  .explain {
    min-height: 5.2em;
  }
  .source,
  .cell b {
    font-size: 13px;
  }
  .source {
    gap: 2px;
  }
  .source span {
    padding-inline: 3px;
  }
  .options button {
    flex: 1;
  }
  button {
    padding-inline: 8px;
    min-height: 41px;
  }
}
@container (max-width: 345px) {
  .hooks {
    grid-template-columns: repeat(3, minmax(0, 1fr)) minmax(0, 1.35fr);
  }
  .source,
  .cell b {
    font-size: clamp(11px, 3.8cqi, 13px);
  }
  .cell span {
    font-size: 11px;
  }
  .source {
    gap: 1px;
  }
  .source span {
    padding-inline: 2px;
  }
  .options,
  .controls {
    gap: 4px;
  }
  button {
    padding-inline: 5px;
    font-size: 13px;
    gap: 3px;
  }
  .play {
    min-width: 68px;
  }
}
</style>
