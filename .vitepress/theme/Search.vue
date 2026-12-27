<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Search, X } from '@lucide/vue'
import { apps, featuredTools, github } from './site'
import notes from '../notes.json'
const emit = defineEmits(['show'])
const modal = ref(),
  field = ref(),
  query = ref(''),
  index = ref([]),
  failed = ref(false)
const results = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return index.value.filter((x) => !x.heading).slice(0, 8)
  const found = []
  for (const item of index.value) {
    const text = item.text.toLowerCase(),
      pos = text.indexOf(q)
    const rank =
      !item.heading && item.title.toLowerCase().includes(q)
        ? 0
        : item.heading?.toLowerCase().includes(q)
          ? 1
          : pos >= 0
            ? 2
            : 3
    if (rank < 3)
      found.push({
        ...item,
        rank,
        preview:
          (pos > 28 ? '…' : '') + item.text.slice(Math.max(0, pos - 28), Math.max(0, pos) + 80)
      })
  }
  return found.sort((a, b) => a.rank - b.rank).slice(0, 30)
})
async function show() {
  emit('show')
  query.value = ''
  modal.value.showModal()
  field.value.focus()
  if (index.value.length) return
  failed.value = false
  try {
    const { data } = await import('./search.data.js')
    index.value = [
      ...apps.map(({ title, description, url, platform }) => ({
        title,
        url,
        text: 'Nice Little APP · 小应用 · ' + platform + ' · ' + description
      })),
      ...data,
      ...featuredTools.map(({ title, repo, description, platform, language }) => ({
        title,
        text: [repo, description, platform, language].join(' · '),
        url: github + '/' + repo
      })),
      ...notes
    ]
  } catch {
    failed.value = true
  }
}
function shortcut(e) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    if (modal.value.open) modal.value.close()
    else show()
  }
}
onMounted(() => window.addEventListener('keydown', shortcut))
onUnmounted(() => window.removeEventListener('keydown', shortcut))
</script>
<template>
  <button class="find" aria-label="搜索文章" @click="show">
    <Search /><span>搜索</span><kbd>⌘ K</kbd>
  </button>
  <dialog ref="modal" aria-label="站内搜索" @click.self="modal.close()">
    <div class="search-panel">
      <div class="query">
        <Search /><input
          ref="field"
          v-model="query"
          placeholder="搜索文章或小应用…"
          aria-label="搜索关键词"
          @keydown.enter="
            (e) => {
              if (!e.isComposing) modal.querySelector('a')?.click()
            }
          "
        /><button aria-label="关闭搜索" @click="modal.close()"><X /></button>
      </div>
      <div class="matches">
        <p v-if="!results.length" role="status">
          {{
            failed
              ? '搜索加载失败，请刷新重试'
              : index.length
                ? '没有匹配的内容，试试「双指针」'
                : '正在加载索引…'
          }}
        </p>
        <a v-for="item in results" :key="item.url" :href="item.url" @click="modal.close()">
          <strong>{{ item.title }}</strong><span v-if="item.heading"> / {{ item.heading }}</span>
          <small>{{ item.preview || item.text.slice(0, 72) }}</small>
        </a>
      </div>
    </div>
  </dialog>
</template>
