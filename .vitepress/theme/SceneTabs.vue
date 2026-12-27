<script setup>
import { inject } from 'vue'
import { ChevronDown } from '@lucide/vue'
import { scenes } from './scenes.mjs'

const { selected, previewScene } = inject('sceneSchedule')
</script>

<template>
  <div id="views" role="group" aria-label="试听风景">
    <button
      v-for="{ id, title } in scenes"
      :key="id"
      :value="id"
      :aria-pressed="id === selected"
      @click="previewScene(id)"
    >
      {{ title }}
    </button>
  </div>
  <label>
    <select aria-label="试听风景" :value="selected" @change="previewScene($event.target.value)">
      <option v-for="{ id, title } in scenes" :key="id" :value="id">{{ title }}</option>
    </select>
    <ChevronDown />
  </label>
</template>

<style scoped>
#views {
  display: flex;
  gap: clamp(18px, 2.3vw, 38px);
  margin-right: 12px;
}
button,
select {
  position: relative;
  height: 44px;
  color: var(--nav-link);
  font-size: 15px;
  font-weight: 550;
}
button[aria-pressed='true']::after {
  content: '';
  position: absolute;
  height: 2px;
  bottom: 2px;
  left: 30%;
  right: 30%;
  background: currentColor;
}
label {
  display: none;
}
@media (max-width: 720px) {
  #views {
    display: none;
  }
  label {
    display: flex;
    position: relative;
    align-items: center;
  }
  select {
    appearance: none;
    padding: 0 22px 0 4px;
    background: transparent;
    font-size: 14px;
    cursor: pointer;
  }
  select:focus-visible {
    outline: 2px solid currentColor;
  }
  label svg {
    position: absolute;
    right: 0;
    width: 16px;
    pointer-events: none;
  }
}
</style>
