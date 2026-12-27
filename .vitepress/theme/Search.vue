<script setup>
import { ref, shallowRef, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { Search, X, Copy, Check, ArrowUpLeft, CornerDownLeft } from '@lucide/vue'
import { apps, featuredTools, github } from './site'
import { createRetriever, fragments } from './retrieve.mjs'
import notes from '../notes.json'
const emit = defineEmits(['show'])
const modal = ref(),
  field = ref(),
  list = ref(),
  query = ref(''),
  search = shallowRef()
const failed = ref(false),
  selected = ref(0),
  copied = ref(''),
  fallback = ref()
const suggestions = [
  'Vue 改了 class，DOM 何时更新？',
  '瀑布钩子会传递什么？',
  '桨叶之间的云为什么会动？'
]
const phrase = computed(() => query.value.trim())
const results = computed(() =>
  (search.value?.(phrase.value) || []).map((item) => ({
    ...item,
    parts: fragments(item.preview ?? item.text.split('\n')[0].slice(0, 78), item.words)
  }))
)
const references = computed(() =>
  results.value.filter((r) => r.preview && r.url.startsWith('/')).slice(0, 3)
)

watch(results, () => {
  selected.value = 0
  copied.value = ''
  if (list.value) list.value.scrollTop = 0
})
async function show() {
  emit('show')
  query.value = ''
  selected.value = 0
  if (!modal.value.open) modal.value.showModal()
  field.value.focus()
  if (list.value) list.value.scrollTop = 0
  if (search.value) return
  failed.value = false
  try {
    const { data } = await import('./search.data.js')
    search.value = createRetriever([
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
    ])
  } catch {
    failed.value = true
  }
}
function setQuery(value) {
  query.value = value
  field.value.focus()
}
function navigate(e) {
  if (e.isComposing || e.keyCode === 229 || !results.value.length) return
  if (e.key === 'Enter') {
    e.preventDefault()
    list.value.querySelectorAll('a')[selected.value]?.click()
    return
  }
  const delta = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0
  if (!delta) return
  e.preventDefault()
  selected.value = (selected.value + delta + results.value.length) % results.value.length
  list.value.querySelectorAll('a')[selected.value]?.scrollIntoView({ block: 'nearest' })
}
async function copy() {
  const term = phrase.value
  const excerpts = references.value.map((r, i) =>
    [
      '[' + (i + 1) + '] ' + [r.title, r.heading, r.author].filter(Boolean).join(' · '),
      new URL(r.url, location.origin).href,
      r.preview
    ].join('\n')
  )
  const text = [
    term,
    '请根据以下原文片段作答，标注引用编号。若材料不足，请指出缺少的依据。',
    ...excerpts
  ].join('\n\n')
  try {
    await navigator.clipboard.writeText(text)
    if (term === phrase.value) copied.value = 'ok'
  } catch {
    if (term !== phrase.value) return
    copied.value = text
    await nextTick()
    fallback.value?.select()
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
          placeholder="输入关键词，或直接提问…"
          aria-label="搜索关键词"
          autocomplete="off"
          role="combobox"
          aria-expanded="true"
          aria-controls="site-matches"
          :aria-activedescendant="results.length ? 'match-' + selected : undefined"
          @keydown="navigate"
        />
        <button v-if="query" class="clear" @click="setQuery('')">清空</button>
        <button aria-label="关闭搜索" @click="modal.close()"><X /></button>
      </div>
      <div v-if="!phrase && !failed" class="suggestions">
        <span>试着问</span>
        <button v-for="s in suggestions" :key="s" @click="setQuery(s)">
          {{ s }} <ArrowUpLeft />
        </button>
      </div>
      <div v-if="phrase && results.length" class="summary" role="status">
        <span>匹配原文</span><span>选择结果可回到出处</span>
      </div>
      <div id="site-matches" ref="list" class="matches" role="listbox" aria-label="搜索结果">
        <p v-if="!results.length" role="status">
          {{
            failed
              ? '索引加载失败。'
              : search
                ? '没有匹配的原文，试试更具体的关键词。'
                : '正在加载索引…'
          }}
          <button v-if="failed" @click="show">重新加载</button>
        </p>
        <a
          v-for="(item, i) in results"
          :id="'match-' + i"
          :key="item.url"
          :href="item.url"
          role="option"
          :aria-selected="selected === i"
          @pointermove="selected = i"
          @focus="selected = i"
          @click="modal.close()"
        >
          <span class="label"
            ><strong>{{ item.title }}</strong
            ><span v-if="item.heading"> · {{ item.heading }}</span>
            <span v-else-if="item.author"> · {{ item.author }}</span></span
          >
          <small v-if="item.parts.length"
            ><template v-for="(part, n) of item.parts" :key="n"
              ><mark v-if="part.hit">{{ part.text }}</mark
              ><template v-else>{{ part.text }}</template></template
            ></small
          >
        </a>
      </div>
      <div class="evidence">
        <span v-if="!phrase || !references.length">只在本地检索，不上传问题</span>
        <template v-else>
          <span role="status">{{
            copied === 'ok'
              ? '已复制问题、原文和链接'
              : copied
                ? '请手动复制'
                : '前 ' + references.length + ' 段原文及出处'
          }}</span>
          <button @click="copy"><Check v-if="copied === 'ok'" /><Copy v-else />复制提问材料</button>
        </template>
        <span v-if="!references.length" class="keys">↑ ↓ 选择 <CornerDownLeft /> 打开</span>
      </div>
      <textarea
        v-if="copied && copied !== 'ok'"
        ref="fallback"
        readonly
        aria-label="提问材料"
        :value="copied"
      />
    </div>
  </dialog>
</template>
<style scoped>
.search-panel {
  display: flex;
  flex-direction: column;
  max-height: 76dvh;
}
.query button,
.evidence,
.evidence button,
.keys,
.summary,
.suggestions button {
  display: flex;
  align-items: center;
}
.query button,
.evidence button {
  min-height: 34px;
}
.suggestions,
.summary,
.evidence {
  font-size: 12px;
  color: var(--vp-c-text-2);
}
.suggestions {
  padding: 14px 22px 10px;
  border-bottom: 1px solid var(--vp-c-divider);
}
.suggestions > span {
  display: block;
  margin-bottom: 5px;
}
.suggestions button {
  width: 100%;
  justify-content: space-between;
  min-height: 32px;
  text-align: left;
  line-height: 1.6;
  font-size: 14px;
  color: var(--vp-c-text-1);
}
.suggestions button:hover,
.evidence button,
.clear,
.matches p button {
  color: var(--vp-c-brand-1);
}
.suggestions svg,
.evidence svg {
  height: 15px;
  width: 15px;
  flex: none;
}
.summary,
.evidence {
  justify-content: space-between;
  gap: 7px;
}
.summary {
  margin: 14px 22px 0;
}
.evidence {
  padding: 7px 22px;
  min-height: 46px;
  border-top: 1px solid var(--vp-c-divider);
}
.evidence button,
.keys {
  gap: 6px;
}
.evidence button {
  font-size: 13px;
  font-weight: 600;
  flex: none;
}
.clear {
  font-size: 13px;
}
.matches {
  overscroll-behavior: contain;
  min-height: 55px;
}
.matches a {
  border-radius: 9px;
  font-size: 15px;
  line-height: 1.45;
}
.matches a[aria-selected='true'] {
  background: var(--panel);
}
.label strong {
  font-weight: 600;
}
.label span {
  color: var(--vp-c-brand-1);
}
.matches small {
  font-size: 13.5px;
  line-height: 1.7;
  margin-top: 4px;
}
mark {
  background: color-mix(in srgb, var(--gold) 36%, transparent);
  color: var(--vp-c-text-1);
  border-radius: 2px;
}
textarea {
  margin: 0 18px 14px;
  padding: 10px;
  height: 115px;
  background: var(--panel);
  font-size: 14px;
  color: inherit;
}
@media (max-width: 600px) {
  dialog {
    top: 4dvh;
  }
  .search-panel {
    max-height: 89dvh;
  }
  .query {
    padding: 8px 13px;
    gap: 8px;
  }
  .query input {
    font-size: 16px;
  }
  .suggestions {
    padding: 12px 16px;
  }
  .suggestions button {
    min-height: 35px;
  }
  .summary {
    margin: 12px 16px 0;
  }
  .matches {
    padding: 6px;
  }
  .matches a {
    padding: 10px;
  }
  .evidence {
    padding: 6px 15px;
  }
  .keys {
    display: none;
  }
}
</style>
