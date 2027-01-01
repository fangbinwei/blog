import { defineConfig, createContentLoader } from 'vitepress'
import { readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { listPosts } from './posts.mjs'
import { iconVersion, mark, projects } from './theme/site.js'
import { sceneBoot, primeHero } from './sceneBoot.mjs'
import legacyImages from './legacyImages.json' with { type: 'json' }

const pages = process.env.BLOG_TARGET === 'pages'
const origin = pages ? 'https://blog.nicelittle.app' : 'https://blog.solaz.top'
const title = 'Sola'
const xml = (s) => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
const archived = new Set()

export default defineConfig({
  vite: { optimizeDeps: { include: ['@lucide/vue', 'medium-zoom'] } },
  srcDir: 'content',
  cleanUrls: pages,
  srcExclude: projects.length ? [] : ['projects/**'],
  lang: 'zh-CN',
  title,
  description: 'Sola 的技术博客',
  // The scene clock owns the dark class, including before hydration.
  appearance: false,
  head: [
    ['script', { id: 'restore-scene' }, sceneBoot],
    ['meta', { name: 'author', content: 'Sola' }],
    ['meta', { property: 'og:site_name', content: title }],
    ['meta', { name: 'application-name', content: title }],
    ['meta', { name: 'apple-mobile-web-app-title', content: title }],
    [
      'link',
      {
        rel: 'icon',
        href: '/favicon.ico' + iconVersion,
        sizes: '16x16 32x32 48x48',
        type: 'image/x-icon'
      }
    ],
    ['link', { rel: 'icon', href: mark, sizes: 'any', type: 'image/svg+xml' }],
    [
      'link',
      { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' + iconVersion, sizes: '180x180' }
    ],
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
  transformHtml(html, _, { page }) {
    if (page !== 'index.md' && page !== 'listen/index.md') return
    // Select a single exposure before blocking stylesheets delay the first request.
    const script = html.match(/<script id="restore-scene">[^]*?<\/script>/)?.[0]
    if (!script) throw Error('Missing scene selection script')
    return html
      .replace(script, '')
      .replace(
        '<link rel="preload stylesheet"',
        () =>
          script +
          '<script id="prime-hero">' +
          primeHero +
          '</script>\n    <link rel="preload stylesheet"'
      )
  },
  transformPageData(page) {
    const path = page.relativePath
      .replace(/(^|\/)index\.md$/, '$1')
      .replace(/\.md$/, pages ? '' : '.html')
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
  async buildEnd({ outDir, pages: sources }) {
    // VitePress links its icon sheet even when the custom theme uses no icons from it.
    if (!(await readFile(join(outDir, 'vp-icons.css'), 'utf8')).trim()) {
      for (const page of [...sources, '404.md']) {
        const file = join(outDir, page.replace(/\.md$/, '.html'))
        const html = await readFile(file, 'utf8')
        await writeFile(
          file,
          html.replace('<link rel="preload stylesheet" href="/vp-icons.css" as="style">', '')
        )
      }
    }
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
