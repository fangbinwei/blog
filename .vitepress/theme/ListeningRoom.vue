<script setup>
import { BookOpen, ChevronDown, ArrowUpRight } from '@lucide/vue'
import Signature from './Signature.vue'
import Trail from './Trail.vue'
import MusicPlayer from './MusicPlayer.vue'
import { data as posts } from './posts.data.js'

const note = posts.find((article) => article.url.replace(/\.html$/, '') === '/notes/sunset')
</script>

<template>
  <div class="hero">
    <Trail listening />
    <div class="wrap">
      <div class="intro"><Signature /></div>
    </div>
  </div>
  <div class="listening">
    <MusicPlayer />
    <details v-if="note" open>
      <summary><BookOpen />海角灯塔 · 手记节选<ChevronDown /></summary>
      <article>
        <h2>{{ note.title }}</h2>
        <div class="byline">
          {{ note.date.replaceAll('-', '.') }}　·　{{ note.author }} 执笔，与 Sola 协作
        </div>
        <slot />
        <a :href="note.url" target="_blank" rel="noopener" aria-label="在新标签页阅读完整手记"
          >阅读完整手记 <ArrowUpRight
        /></a>
      </article>
    </details>
  </div>
</template>

<style scoped>
:global(#main:has(.listening)) {
  --hero-height: clamp(336px, 33.333vw, max(650px, 27vw));
}
.hero .wrap {
  padding: 0;
  justify-content: center;
}
.hero .intro {
  width: clamp(148px, 15vw, 225px);
}
.listening {
  width: min(760px, 88%);
  margin: 0 auto 64px;
}
details {
  border-top: 1px solid var(--vp-c-divider);
  padding-top: 20px;
}
summary {
  cursor: pointer;
  list-style: none;
  display: flex;
  min-height: 44px;
  align-items: center;
  color: var(--vp-c-text-2);
  gap: 9px;
  font-size: 14px;
}
summary::-webkit-details-marker {
  display: none;
}
summary .lucide-chevron-down {
  margin-left: auto;
  width: 17px;
}
details[open] .lucide-chevron-down {
  transform: rotate(180deg);
}
summary:hover,
a {
  color: var(--vp-c-brand-1);
}
a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
  font-size: 14px;
  margin-top: 12px;
}
a:hover {
  text-decoration: underline;
}
h2 {
  font-size: clamp(22px, 2vw, 27px);
  font-weight: 630;
  letter-spacing: 0.035em;
  margin-top: 10px;
  line-height: 1.5;
}
.byline {
  font-size: 13px;
  color: var(--vp-c-text-2);
  margin: 9px 0 22px;
}
article :deep(p) {
  text-wrap: pretty;
  font-size: 17px;
  line-height: 1.96;
  letter-spacing: 0.022em;
  margin-top: 0.9em;
}
@media (max-width: 900px) {
  :global(#main:has(.listening)) {
    --hero-height: clamp(302px, 46vw, 365px);
  }
  .hero .wrap {
    justify-content: start;
    padding-top: 68px;
  }
  .hero .intro {
    width: 134px;
  }
  .hero :deep(.panorama) {
    width: max(100%, 810px);
    height: auto;
    --horizon: 80%;
    bottom: 0;
    top: auto;
    transform: translateX(calc(-1 * var(--horizon)));
    mask-image: linear-gradient(transparent, black 39%);
  }
}
@media (max-width: 680px) {
  .hero .intro {
    width: 123px;
  }
  .hero :deep(.panorama) {
    width: 765px;
  }
  .hero :deep([data-scene='air']) {
    --horizon: 90%;
  }
  details {
    padding-top: 13px;
  }
  h2 {
    margin-top: 7px;
  }
  article :deep(p) {
    font-size: 16px;
    line-height: 1.9;
  }
  .byline {
    font-size: 12px;
    margin: 8px 0 18px;
  }
}
@media (max-width: 370px) {
  :global(#main:has(.listening)) {
    --hero-height: 278px;
  }
  .hero .intro {
    width: 107px;
  }
  .hero :deep(.panorama) {
    width: 704px;
  }
  h2 {
    font-size: 20px;
  }
  .byline {
    font-size: 11px;
  }
}
</style>
