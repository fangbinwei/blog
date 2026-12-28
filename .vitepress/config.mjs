import { defineConfig, createContentLoader } from 'vitepress'
import { writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { listPosts } from './posts.mjs'
import { mark, projects } from './theme/site.js'
import { signPanoramas } from '../scripts/sign-panoramas.mjs'
import { sceneBoot } from './sceneBoot.mjs'
import legacyImages from './legacyImages.json' with { type: 'json' }

const origin = 'https://blog.solaz.top'
const title = "Sleepwalker's Blog"
const xml = (s) => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
const archived = new Set()

export default defineConfig({
  vite: { optimizeDeps: { include: ['@lucide/vue', 'medium-zoom'] } },
  srcDir: 'content',
  srcExclude: projects.length ? [] : ['projects/**'],
  lang: 'zh-CN',
  title,
  description: 'Sola 的技术博客',
  // The scene clock owns the dark class, including before hydration.
  appearance: false,
  head: [
    ['script', { id: 'restore-scene' }, sceneBoot],
    ['meta', { name: 'author', content: 'Sola' }],
    ['link', { rel: 'icon', href: mark, type: 'image/svg+xml' }],
    ['link', { rel: 'alternate', type: 'application/rss+xml', title, href: '/feed.xml' }]
  ],
  markdown: {
    lineNumbers: true,
    headers: { level: [2, 3] },
    config(md) {
      // Reserve the original diagrams' space before a search result scrolls to its heading.
      const image = md.renderer.rules.image
      md.renderer.rules.image = (tokens, index, ...args) => {
        const token = tokens[index]
        const size = legacyImages[token.attrGet('src')]
        if (size) {
          token.attrSet('width', String(size[0]))
          token.attrSet('height', String(size[1]))
          token.attrSet('loading', 'lazy')
        }
        return image(tokens, index, ...args)
      }
    }
  },
  transformPageData(page) {
    const path = page.relativePath.replace(/(^|\/)index\.md$/, '$1').replace(/\.md$/, '.html')
    const head = (page.frontmatter.head ||= [])
    // The global fallback covers VitePress's generated 404. Each normal
    // page needs its own tag so the client router can swap it on navigation.
    head.push(['meta', { name: 'author', content: page.frontmatter.author || 'Sola' }])
    if (page.frontmatter.archived) {
      archived.add(path)
      head.push(['meta', { name: 'robots', content: 'noindex' }])
    }
    head.push(['link', { rel: 'canonical', href: origin + '/' + path }])
  },
  sitemap: {
    hostname: origin,
    transformItems: (items) => items.filter((i) => !archived.has(i.url))
  },
  async buildEnd({ outDir }) {
    await signPanoramas(outDir)
    const posts = await createContentLoader('**/*.md', { transform: listPosts }).load()
    const items = posts
      .map(
        ({ title, description, date, url, author }) => `<item>
      <title>${xml(title)}</title><description>${xml(description)}</description>
      <dc:creator>${xml(author || 'Sola')}</dc:creator>
      <link>${origin}${xml(url)}</link><guid>${origin}${xml(url)}</guid>
      <pubDate>${new Date(date + 'T00:00:00Z').toUTCString()}</pubDate>
    </item>`
      )
      .join('\n')
    await writeFile(
      join(outDir, 'feed.xml'),
      `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><title>${title}</title><link>${origin}/</link><language>zh-CN</language>
<description>Sola 的技术博客</description>${items}</channel></rss>`
    )
    await writeFile(
      join(outDir, 'robots.txt'),
      `User-agent: *\nAllow: /\nSitemap: ${origin}/sitemap.xml\n`
    )
  }
})
