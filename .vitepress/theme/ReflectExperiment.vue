<script setup>
import { ref } from 'vue'
import { ArrowRight, Play, RotateCcw } from '@lucide/vue'
import { inspectAssignment } from './reflect.mjs'

const choices = [
  { key: 'proxy', label: '代理', note: '代理拦截赋值和属性定义，最终写入 target。' },
  { key: 'target', label: '原对象', note: '属性直接写到 target 上，代理只拦截了最初的赋值。' },
  { key: 'other', label: '另一对象', note: '新属性建在 other 上，target 保留原值。' }
]
const draft = ref('A')
const mode = ref(choices[0])
const result = ref(inspectAssignment(mode.value.key))

function write(choice = mode.value) {
  mode.value = choice
  result.value = inspectAssignment(choice.key, draft.value)
}
function reset() {
  draft.value = 'A'
  write(choices[0])
}
</script>

<template>
  <div class="live-demo reflect-study" role="group" aria-label="Reflect.set 赋值实验">
    <strong><slot /></strong>
    <div class="hint">切换 Reflect.set 的第四个参数 receiver，观察赋值经过哪些拦截器。</div>
    <div class="receivers" role="group" aria-label="选择 receiver 并执行赋值">
      <button
        v-for="choice in choices"
        :key="choice.key"
        type="button"
        :aria-pressed="mode.key === choice.key"
        @click="write(choice)"
      >
        {{ choice.label }} <span>{{ choice.key }}</span>
      </button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="report">
        <div class="source">
          Reflect.set(target, "a", <wbr />{{ JSON.stringify(result.value) }}, <b>{{ mode.key }}</b>)
        </div>
        <div class="states">
          <div class="cell trace">
            <span>拦截顺序</span>
            <div>
              <template v-for="(event, index) in result.events" :key="event">
                <ArrowRight v-if="index" /><b>{{ event }}</b>
              </template>
            </div>
          </div>
          <div
            v-for="key in ['target', 'other']"
            :key="key"
            class="cell"
            :class="{ written: result.destination === key }"
          >
            <span>{{ key }}.a</span>
            <div>
              {{ key === 'target' ? '"a"' : '未创建' }}
              <template v-if="result.destination === key">
                <ArrowRight /><b>{{ JSON.stringify(result[key]) }}</b>
              </template>
            </div>
          </div>
        </div>
      </div>
      <div class="outcome">
        {{ mode.note }} <b>proxy.a</b> 读到 <b>{{ JSON.stringify(result.proxy) }}</b>。
      </div>
    </div>
    <form @submit.prevent="write()">
      <label>
        proxy.a =
        <input
          v-model="draft"
          maxlength="12"
          aria-label="写入 proxy.a 的字符串"
          autocomplete="off"
          spellcheck="false"
        />
      </label>
      <button class="run" type="submit"><Play />写入</button>
      <button type="button" @click="reset"><RotateCcw />重置</button>
    </form>
    <div class="hint">
      每次都从可写属性 target.a = "a" 和空对象 other 开始。两个拦截器均返回 Reflect
      的执行结果，避免严格模式下的赋值错误。
    </div>
  </div>
</template>

<style scoped>
.reflect-study {
  container-type: inline-size;
  border: 1px solid var(--vp-c-divider);
  border-radius: 16px;
  padding: clamp(14px, 3.2vw, 24px);
  font-size: 14px;
  line-height: 1.65;
}
strong {
  display: block;
  font-size: 18px;
  font-weight: 650;
  line-height: 1.5;
  text-wrap: balance;
}
button,
.receivers,
form,
label,
.cell div {
  display: flex;
  align-items: center;
  gap: 5px;
}
button {
  font-weight: 560;
  justify-content: center;
  min-height: 38px;
  border-radius: 8px;
  padding-inline: 13px;
}
.hint {
  margin-top: 5px;
  font-size: 13px;
  color: var(--vp-c-text-2);
}
.receivers {
  margin: 15px 0 12px;
}
button:hover:not(:disabled):not([aria-pressed='true']) {
  background: var(--paper);
}
.receivers button[aria-pressed='true'],
.run,
button.run:hover:not(:disabled):not([aria-pressed='true']) {
  background: var(--vp-c-brand-1);
  color: var(--paper);
}
.report {
  background: var(--paper);
  border-radius: 11px;
  text-align: center;
  overflow: hidden;
}
.source {
  padding: 12px;
  border-bottom: 1px solid var(--vp-c-divider);
  white-space: pre-wrap;
  text-wrap: balance;
}
label,
input,
b,
.receivers span,
.source,
.cell div {
  font-family: var(--vp-font-family-mono);
}
.source b,
.cell b {
  font-weight: 650;
  color: var(--vp-c-brand-1);
}
.states {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr;
}
.cell {
  padding: 12px 5px;
  min-width: 0;
  color: var(--vp-c-text-2);
}
.cell + .cell {
  border-left: 1px solid var(--vp-c-divider);
}
.cell span {
  display: block;
  font-size: 12px;
  margin-bottom: 4px;
}
.cell div {
  justify-content: center;
  font-size: 13px;
  flex-wrap: wrap;
}
.cell b {
  white-space: pre-wrap;
  min-width: 0;
}
.written {
  background: color-mix(in srgb, var(--vp-c-brand-1) 10%, var(--paper));
}
.outcome {
  margin: 15px 0 12px;
  text-wrap: pretty;
}
.outcome b {
  font-weight: 550;
  font-size: 13px;
  white-space: pre-wrap;
}
label,
input {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
}
label {
  gap: 10px;
}
input {
  padding: 0 10px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  height: 38px;
  background: var(--paper);
  font-size: 16px;
}
input:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
form {
  margin-bottom: 12px;
  gap: 8px;
}
@container (max-width:560px) {
  .states {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .trace {
    grid-column: span 2;
    border-bottom: 1px solid var(--vp-c-divider);
  }
  .trace + .cell {
    border: 0;
  }
  .receivers button {
    flex: 1;
    padding-inline: 4px;
  }
}
@container (max-width:425px) {
  .receivers button {
    flex-direction: column;
    gap: 0;
    padding-block: 6px;
  }
  .receivers span,
  .source {
    font-size: 12px;
  }
  .cell {
    padding-block: 9px;
  }
  .trace {
    display: flex;
    justify-content: center;
    align-items: baseline;
    gap: 8px;
    flex-wrap: wrap;
  }
  .trace span {
    margin: 0;
  }
  form,
  label {
    gap: 5px;
    font-size: 13px;
  }
  form button {
    padding-inline: 8px;
    gap: 4px;
  }
}
@container (max-width:310px) {
  form button .lucide {
    display: none;
  }
  .trace div {
    font-size: 12px;
  }
}
</style>
