<script setup>
import { ref, computed } from 'vue'
import { useData } from 'vitepress'
import { Copy, Sparkles, X } from '@lucide/vue'
const { page, frontmatter } = useData()
const modal = ref(),
  preview = ref()
const parts = ref([]),
  section = ref(0),
  feedback = ref('')
const questions = [
  ['解释原理', '用最小的可运行示例解释这段原理，并给出预期结果。'],
  ['寻找反例', '找一个能检验这段结论的边界情况，区分原文和你的推断。'],
  ['核对版本差异', '结合文章年代说明哪些结论依赖版本。无法确认的部分请明确标注。']
]
const question = ref(questions[0][1])
function show() {
  const body = document.querySelector('.reader article .vp-doc')
  // Read visible Markdown only, excluding buttons, copy affordances and line numbers.
  const sections = []
  for (const el of body.querySelectorAll('h1,h2,h3,h4,h5,h6,p,li,pre,table')) {
    if (el.closest('.live-demo') || el.parentElement.closest('li,table,pre')) continue
    if (el.matches('h1,h2'))
      sections.push({
        id: el.id,
        title: el.innerText.trim(),
        text: '',
        top: el.getBoundingClientRect().top
      })
    else if (sections.length) sections.at(-1).text += el.innerText.trim() + '\n'
  }
  parts.value = sections
  const hash = location.hash
  const target = sections.findIndex((s) => hash === '#' + encodeURIComponent(s.id))
  section.value =
    target >= 0
      ? target
      : Math.max(
          0,
          sections.findLastIndex((s) => s.top <= 100)
        )
  feedback.value = ''
  modal.value.showModal()
}
const prompt = computed(() => {
  const part = parts.value[section.value]
  if (!part) return ''
  const url =
    location.origin +
    '/' +
    page.value.relativePath.replace(/\.md$/, '.html') +
    '#' +
    encodeURIComponent(part.id)
  const text = part.text.length > 4000 ? part.text.slice(0, 4000) + '…（节选）' : part.text
  return [
    question.value,
    '',
    [frontmatter.value.title, frontmatter.value.author, frontmatter.value.date]
      .filter(Boolean)
      .join(' · '),
    part.title,
    url,
    '',
    '以下是文章节选，供参考。',
    text
  ].join('\n')
})
async function copy() {
  try {
    await navigator.clipboard.writeText(prompt.value)
    feedback.value = '已复制，可以粘贴到你使用的 AI 工具。'
  } catch {
    preview.value.select()
    feedback.value = '已选中，请手动复制。'
  }
}
</script>
<template>
  <button class="ask" @click="show"><Sparkles /> 带着原文问 AI</button>
  <dialog ref="modal" aria-label="生成提问材料" @click.self="modal.close()">
    <form class="ask-box" method="dialog" @change="feedback = ''">
      <div>
        <strong>带着原文问 AI</strong><button aria-label="关闭"><X /></button>
      </div>
      <p>在本地整理问题、原文和出处。复制后可自行粘贴到 AI 工具，本站不会发送内容。</p>
      <label
        >原文章节<select v-model="section">
          <option v-for="(s, i) in parts" :value="i" :key="i">{{ s.title }}</option>
        </select></label
      >
      <label
        >想了解什么<select v-model="question">
          <option v-for="[label, q] in questions" :key="label" :value="q">{{ label }}</option>
        </select></label
      >
      <textarea ref="preview" aria-label="提问预览" readonly :value="prompt"></textarea>
      <div>
        <small role="status">{{ feedback }}</small><button type="button" @click="copy">
          <Copy />复制提问
        </button>
      </div>
    </form>
  </dialog>
</template>
