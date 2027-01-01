<script setup>
import { useData } from 'vitepress'
import Ask from './Ask.vue'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import mediumZoom from 'medium-zoom'
import { data as posts } from './posts.data.js'
import { ArrowLeft, ArrowRight } from '@lucide/vue'
const { page, frontmatter: fm, site } = useData()
const related = computed(() =>
  posts
    .filter(
      (p) =>
        p.category === fm.value.category &&
        p.url !==
          '/' + page.value.relativePath.replace(/\.md$/, site.value.cleanUrls ? '' : '.html')
    )
    .slice(0, 3)
)
const wide = ref(false)
let media
function sync() {
  wide.value = media.matches
}
onMounted(() => {
  media = window.matchMedia('(min-width: 901px)')
  sync()
  media.addEventListener('change', sync)
})
onUnmounted(() => media?.removeEventListener('change', sync))
let zoom
onMounted(
  () =>
    (zoom = mediumZoom('.vp-doc img:not([data-no-zoom])', {
      background: 'var(--vp-c-bg)',
      margin: 18
    }))
)
onUnmounted(() => zoom?.detach())
</script>
<template>
  <div class="wrap reader">
    <article>
      <div class="meta">
        <a href="/guide/"><ArrowLeft :size="16" />文章</a><i /><b>{{ fm.category }}</b
        ><i /><time>{{ fm.date }}</time
        ><Ask v-if="!fm.archived" />
      </div>
      <Content class="vp-doc" />
      <p v-if="fm.archived">
        这篇笔记尚无正文。<a class="accent" href="/guide/">浏览其他文章 →</a>
      </p>
      <div class="related" v-if="related.length">
        <h2>继续阅读</h2>
        <a v-for="p in related" :href="p.url" :key="p.url">{{ p.title }} <ArrowRight /></a>
      </div>
    </article>
    <aside>
      <div class="vista" :data-subject="fm.scene" aria-hidden="true" />
      <div class="contents">
        <details :open="wide" v-if="page.headers.length">
          <summary>文章目录</summary>
          <a v-for="h in page.headers" :key="h.slug" :href="h.link">{{ h.title }}</a>
        </details>
        <a href="#main">回到顶部 ↑</a>
      </div>
    </aside>
  </div>
</template>
