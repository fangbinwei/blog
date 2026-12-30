<script setup>
import { computed, ref, watch, onMounted } from 'vue'
import { useSceneSchedule } from './useSceneSchedule'
import { useData } from 'vitepress'
import { Sun, Sunset, Moon, Menu, X, Rss, Ghost, Star, ArrowUpRight, Music } from '@lucide/vue'
import { skyNames } from './scenes.mjs'
import SceneTabs from './SceneTabs.vue'
import Home from './Home.vue'
import Archive from './Archive.vue'
import Article from './Article.vue'
import Search from './Search.vue'
import Horizon from './Horizon.vue'
import { github, mark, projects } from './site'
const { frontmatter: fm, page, isDark } = useData()
const open = ref(false)
const nav = [
  ['home', '首页', '/'],
  ['archive', '文章', '/guide/'],
  ['apps', '小应用', '/#apps']
]
if (projects.length) nav.push(['projects', '开源项目', '/projects/'])
watch(
  () => page.value.relativePath,
  () => (open.value = false)
)
const listening = computed(() => fm.value.layout === 'listen')
const { toggleTheme, nextPhase, skyLoading, listenUrl } = useSceneSchedule(isDark)

const mounted = ref(false)
onMounted(() => (mounted.value = true))
</script>
<template>
  <a href="#main" class="skip">跳到内容</a>
  <header :class="{ overlay: fm.layout === 'home' || listening }" @keydown.esc="open = false">
    <div class="wrap top">
      <a class="logo" href="/" aria-label="Sola，返回首页" @click="open = false">
        <svg viewBox="0 0 40 40" aria-hidden="true"><use :href="mark + '#sola'" /></svg>
      </a>
      <nav v-if="!listening" id="links" :class="{ open }" aria-label="主导航">
        <a
          v-for="[id, label, url] in nav"
          :key="id"
          :href="url"
          @click="open = false"
          :aria-current="!page.isNotFound && (fm.layout || 'archive') === id ? 'page' : null"
          >{{ label }}</a
        >
      </nav>
      <div class="tools">
        <SceneTabs v-if="listening" />
        <template v-else>
          <Search @show="open = false" />
          <a :href="listenUrl" aria-label="音乐试听" title="音乐试听"><Music /></a>
        </template>
        <button
          :id="listening ? 'sky' : undefined"
          type="button"
          :aria-busy="skyLoading"
          :aria-label="'切换到' + skyNames[mounted ? nextPhase : 'dusk']"
          :title="'切换到' + skyNames[mounted ? nextPhase : 'dusk']"
          @click="toggleTheme"
        >
          <Sun v-if="mounted && nextPhase === 'day'" /><Moon
            v-else-if="mounted && nextPhase === 'night'"
          /><Sunset v-else />
        </button>
        <a class="gh" :href="github" aria-label="Sola 的 GitHub" target="_blank" rel="noopener"
          ><svg viewBox="0 0 24 24" fill="currentColor">
            <path
              d="M12 .7a11.5 11.5 0 0 0-3.64 22.41c.58.11.79-.25.79-.56v-2.14c-3.2.69-3.88-1.36-3.88-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.19 1.76 1.19 1.02 1.76 2.69 1.25 3.35.96.1-.75.4-1.25.73-1.54-2.56-.29-5.25-1.28-5.25-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.51-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.76 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.59.24 2.76.12 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.7 5.39-5.26 5.68.42.36.78 1.05.78 2.12v3.16c0 .31.21.68.79.56A11.5 11.5 0 0 0 12 .7Z"
            /></svg
        ></a>
        <button
          v-if="!listening"
          class="toggle"
          aria-label="导航菜单"
          :aria-expanded="open"
          aria-controls="links"
          @click="open = !open"
        >
          <X v-if="open" /><Menu v-else />
        </button>
      </div>
    </div>
  </header>
  <main id="main">
    <section v-if="page.isNotFound" class="wrap inner lost">
      <div class="vista" aria-hidden="true" />
      <Ghost :size="44" />
      <h1>404 · 走错路了</h1>
      <a class="accent" href="/guide/">回到文章归档 →</a>
    </section>
    <Home v-else-if="fm.layout === 'home'" />
    <Content v-else-if="listening" />
    <Archive v-else-if="fm.layout === 'archive'" />
    <section v-else-if="projects.length && fm.layout === 'projects'" class="wrap inner">
      <p class="eyebrow">Selected open source</p>
      <h1>精选开源项目</h1>
      <div class="project-grid">
        <article v-for="project in projects" :key="project.repo">
          <div class="project-meta">
            <small>{{ project.platform }} · {{ project.language }}</small>
            <span v-if="project.stars" class="stars" :aria-label="project.stars + ' GitHub stars'"
              ><Star />{{ project.stars }}</span
            >
          </div>
          <h2>
            <a :href="github + '/' + project.repo" target="_blank" rel="noopener">{{
              project.title
            }}</a>
          </h2>
          <p>{{ project.description }}</p>
          <div class="project-actions">
            <a :href="project.url" target="_blank" rel="noopener"
              >{{ project.action }} <ArrowUpRight
            /></a>
            <a :href="github + '/' + project.repo" target="_blank" rel="noopener"
              >GitHub <ArrowUpRight
            /></a>
          </div>
        </article>
      </div>
    </section>
    <Article v-else :key="page.relativePath" />
  </main>
  <footer>
    <div class="wrap credits">
      <!-- A visitor's local year can differ from the static build's year. -->
      <span data-allow-mismatch="text">© 2018–{{ new Date().getFullYear() }} Sola</span>
      <a :href="github" target="_blank" rel="noopener">GitHub</a>
      <a href="/feed.xml" target="_blank" rel="noopener"><Rss :size="15" /> RSS 订阅</a>
    </div>
    <Horizon />
  </footer>
</template>
