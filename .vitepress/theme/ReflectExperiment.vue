<script setup>
import { ref } from 'vue'
import { traceAssignment } from './reflect.mjs'
const mode = ref(true),
  output = ref()
function run(receiver) {
  mode.value = receiver
  output.value = traceAssignment(receiver)
}
</script>
<template>
  <div class="live-demo">
    <strong>今天重读 · 一次赋值会触发几个拦截器？</strong>
    <p>选择 Reflect.set 的第四个参数，在当前浏览器执行 <code>proxy.a = 'A'</code>。</p>
    <div class="filters">
      <button
        v-for="v in [true, false]"
        :key="String(v)"
        :aria-pressed="Boolean(output) && mode === v"
        @click="run(v)"
      >
        {{ v ? '代理 receiver' : '原对象 target' }}
      </button>
    </div>
    <div v-if="output" role="status">
      <p>
        <code>{{ output.events.join(' → ') }}</code
        >　最终值为 {{ output.value }}
      </p>
      {{
        mode
          ? '写入经过代理的属性定义操作，因此还会触发 defineProperty。'
          : '写入直接落在原对象上，因此不会触发代理的 defineProperty。'
      }}
    </div>
    <p>
      这里使用可写的数据属性。两个拦截器都返回 Reflect
      的结果，避免原文示例省略返回值导致严格模式下赋值报错。
    </p>
  </div>
</template>
