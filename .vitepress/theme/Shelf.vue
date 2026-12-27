<script setup>
import { ref, computed } from 'vue'
import { RotateCcw, ArrowLeft, ArrowRight } from '@lucide/vue'
import { moveZeroes } from './trace.mjs'
const samples = [
  ['整理书架', [0, 1, 0, 3, 12]],
  ['连续空位', [1, 0, 0, 3, 12]],
  ['没有空位', [1, 3, 12, 2, 5]],
  ['全是空位', [0, 0, 0, 0, 0]]
]
const labels = { 0: '空', 1: '诗', 3: '史', 12: '画', 2: '经', 5: '集' }
const code = [
  'let j = 0',
  'for (let c = 0; c < nums.length; c++) {',
  '  if (nums[c] !== 0) {',
  '    nums[j++] = nums[c]',
  '  }',
  '}',
  'while (j < nums.length) nums[j++] = 0'
]
const example = ref(0),
  step = ref(0)
function selectSample(index) {
  step.value = 0
  example.value = index
}
const frames = computed(() => moveZeroes(samples[example.value][1]))
const f = computed(() => frames.value[step.value])
const last = computed(() => frames.value.length - 1)
</script>
<template>
  <div class="shelf">
    <div class="filters">
      <button
        v-for="([name], i) in samples"
        :key="name"
        :aria-pressed="i === example"
        @click="selectSample(i)"
      >
        {{ name }}
      </button>
    </div>
    <div class="rack" aria-live="polite">
      <div
        v-for="(value, i) in f.values"
        :key="i"
        :class="{ written: i < f.j, unused: i >= f.j && i < f.c }"
      >
        <span class="read">{{ f.c === i ? '读 ↓' : '' }}</span>
        <div class="book" :class="{ empty: !value }">
          <strong>{{ labels[value] }}</strong><small>{{ value }}</small>
        </div>
        <span class="write">{{ f.j === i ? '↑ 写' : '' }}</span>
      </div>
    </div>
    <div class="steps">
      <button title="重新开始" aria-label="重新开始" @click="step = 0"><RotateCcw /></button>
      <span>{{ step }} / {{ last }} 步</span>
      <button :disabled="!step" aria-label="上一步" @click="step--"><ArrowLeft /></button>
      <button class="next" @click="step = step === last ? 0 : step + 1">
        {{ step === last ? '再试一次' : '下一步' }}<ArrowRight />
      </button>
    </div>
    <input aria-label="执行进度" type="range" min="0" :max="last" v-model.number="step" />
    <div class="explain" aria-live="polite">
      <strong>{{ step === last ? '整理完成。' : '' }}{{ f.note }}</strong>
      <p v-if="step === last">非零元素的顺序保持不变，所有空位都在右边。</p>
      <p v-else-if="f.j < f.c">
        绿色区域已经排好。虚线格子可以覆盖，里面留下的旧值不参与后续读取。
      </p>
      <p v-else>读指针 c 找下一本书，写指针 j 标记下一次写入的位置。</p>
    </div>
    <pre
      aria-label="当前执行的代码"
    ><code v-for="(line,i) in code" :key="i" :class="{current:f.line===i}">{{line}}</code></pre>
  </div>
</template>
