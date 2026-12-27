<script setup>
import { ref, computed } from 'vue'
import { data as posts } from './posts.data.js'
import { ArrowUpRight } from '@lucide/vue'
const category = ref('全部')
const categories = ['全部', ...new Set(posts.map((p) => p.category))]
const groups = computed(() => {
  const groups = new Map()
  for (const p of posts) {
    if (category.value !== '全部' && category.value !== p.category) continue
    const year = p.date.slice(0, 4)
    if (!groups.has(year)) groups.set(year, [])
    groups.get(year).push(p)
  }
  return Array.from(groups)
})
</script>
<template>
  <section class="wrap inner archive">
    <div class="archive-heading">
      <div class="vista" aria-hidden="true" />
      <p class="eyebrow">Writing</p>
      <h1>文章归档</h1>
    </div>
    <div class="filters">
      <button v-for="c in categories" :key="c" @click="category = c" :aria-pressed="category === c">
        {{ c }}
      </button>
    </div>
    <section v-for="[year, articles] in groups" :key="year" class="year">
      <h2>{{ year }}</h2>
      <div>
        <a v-for="post in articles" :key="post.url" :href="post.url"
          ><time :datetime="post.date">{{ post.date.slice(5).replace('-', '.') }}</time
          ><strong>{{ post.title }}</strong
          ><small>{{ post.category }}</small
          ><ArrowUpRight
        /></a>
      </div>
    </section>
  </section>
</template>
