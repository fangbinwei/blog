<script setup>
import { ArrowRight, ArrowUpRight, Blocks, Star, BookOpen, FolderGit2 } from '@lucide/vue'
import { data as posts } from './posts.data.js'
import { apps, featuredTools, github } from './site'
import notes from '../notes.json'
import Cover from './Cover.vue'
import Trail from './Trail.vue'
import Signature from './Signature.vue'
import BridgeArt from './BridgeArt.vue'
</script>
<template>
  <section class="hero">
    <Trail />
    <div class="wrap">
      <h1 class="intro">
        <span class="visually-hidden">sola</span>
        <Signature />
      </h1>
      <div class="actions">
        <a href="/guide/" class="primary">浏览文章 <ArrowRight /></a>
        <a href="#apps"><Blocks /> 我的小应用</a>
      </div>
    </div>
  </section>
  <div class="wrap columns">
    <section>
      <div class="section-title">
        <h2><BookOpen />最新文章</h2>
        <a href="/guide/">全部文章 <ArrowRight /></a>
      </div>
      <a v-for="post in posts.slice(0, 5)" :key="post.url" :href="post.url" class="story">
        <Cover :category="post.category" :url="post.url" :scene="post.scene" />
        <div>
          <div class="meta">
            <b>{{ post.category }}</b><i />{{ post.date.replaceAll('-', '.') }}
            <template v-if="post.author">
              <i class="credit" /><span class="credit">{{ post.author }}</span>
            </template>
          </div>
          <h3>{{ post.title }}</h3>
          <p>{{ post.description }}</p>
        </div>
      </a>
    </section>
    <aside>
      <section id="apps" aria-labelledby="app-title">
        <div class="section-title">
          <h2 id="app-title"><Blocks />Nice Little APP</h2>
        </div>
        <a
          v-for="app in apps"
          :key="app.url"
          class="app-card"
          :href="app.url"
          rel="noopener"
          target="_blank"
        >
          <div class="app-heading">
            <img :src="app.icon" alt="" width="50" height="50" />
            <div>
              <h3>{{ app.title }}</h3>
              <small>{{ app.platform }}</small>
            </div>
            <ArrowUpRight />
          </div>
          <BridgeArt v-if="app.title === 'ScreenBridge'" />
          <p>{{ app.description }}</p>
          <span>在线体验 <ArrowRight /></span>
        </a>
      </section>
      <section v-if="featuredTools.length" aria-label="精选开源">
        <div class="section-title">
          <h2><FolderGit2 />精选开源</h2>
          <a href="/projects/">查看精选 <ArrowRight /></a>
        </div>
        <a
          class="side-link tool"
          v-for="tool in featuredTools.slice(0, 3)"
          :key="tool.repo"
          :href="github + '/' + tool.repo"
          target="_blank"
          rel="noopener"
        >
          <strong
            >{{ tool.title }} <span v-if="tool.stars" class="stars"><Star />{{ tool.stars }}</span
            ><ArrowUpRight v-else
          /></strong>
          <p>{{ tool.description }}</p>
        </a>
      </section>
      <template v-if="notes.length"
        ><div class="section-title"><h2>公开笔记</h2></div>
        <a class="side-link" v-for="n in notes.slice(0, 5)" :key="n.url" :href="n.url"
          >{{ n.title }} ↗</a
        ></template
      >
    </aside>
  </div>
</template>
<style scoped>
#apps:not(:last-child) {
  margin-bottom: 40px;
}
.app-card {
  display: block;
  max-width: 415px;
  border: 1px solid var(--vp-c-divider);
  background: var(--panel);
  border-radius: 17px;
  padding: 20px 22px;
}
.app-card + .app-card {
  margin-top: 18px;
}
.app-card:hover {
  border-color: var(--vp-c-brand-1);
}
.app-heading,
.app-card span {
  display: flex;
  align-items: center;
  gap: 10px;
}
.app-heading h3 {
  font-weight: 700;
  font-size: 19px;
  letter-spacing: -0.025em;
}
.app-heading small,
.app-card p {
  color: var(--vp-c-text-2);
}
.app-heading > svg {
  margin-left: auto;
}
.app-card p {
  font-size: 14px;
  line-height: 1.7;
}
.app-card span {
  margin-top: 14px;
  color: var(--vp-c-brand-1);
  font-size: 14px;
  font-weight: 600;
  gap: 5px;
}
</style>
