import { readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import tracks from './tracks.json' with { type: 'json' }
import { DOMParser, parseHTML } from 'linkedom'
import sharp from 'sharp'
import { createHash } from 'node:crypto'
import panoramas from '../tests/panoramas.json' with { type: 'json' }
import previews from '../.vitepress/previews.json' with { type: 'json' }
import legacy from '../tests/legacy.json' with { type: 'json' }
import { apps, guide, projects, featuredTools, github, mark } from '../.vitepress/theme/site.js'
import { sceneImage, scenes, seasonIds, airAsset } from '../.vitepress/theme/scenes.mjs'
import { createRetriever } from '../.vitepress/theme/retrieve.mjs'
import legacyImages from '../.vitepress/legacyImages.json' with { type: 'json' }
import { publicFiles } from './public-files.mjs'

const root = resolve('.vitepress/dist')
const files = publicFiles(root)
const read = (file) => readFileSync(join(root, file), 'utf8')
const origin = 'https://blog.solaz.top'
const pages = new Map()
for (const file of files) {
  if (!file.endsWith('.html')) continue
  const { document } = parseHTML(read(file))
  const prime = document.getElementById('prime-hero')
  if (document.querySelector('.panorama')) {
    const head = document.head
    const nodes = [...head.children]
    const restore = nodes.indexOf(document.getElementById('restore-scene'))
    const start = nodes.indexOf(prime)
    const css = nodes.indexOf(head.querySelector('link[as=style]'))
    assert(restore >= 0 && start > restore && css > start, 'Check panorama priority on ' + file)
    assert(!head.querySelector('link[href="/vp-icons.css"]') || read('vp-icons.css').trim())
  } else assert(!prime, 'Unused panorama request on ' + file)
  pages.set(file, document)
}
const resolveFile = (path) => (path.endsWith('/') ? path + 'index.html' : path)
for (const path of ['/', '/guide/', '/404.html', ...Object.keys(legacy)])
  assert.ok(pages.has(resolveFile(path)), path)
const home = pages.get('/index.html')
const listen = pages.get('/listen/index.html')
assert.ok(home.querySelector('header a[href="/listen/"]'))
assert.ok(!home.querySelector('audio, link[href$=".mp3"]'))
const player = listen.querySelector('audio')
assert.equal(player.getAttribute('data-src'), '/music/' + tracks[0].id + '.mp3')
assert.equal(player.getAttribute('preload'), 'none')
assert.ok(!player.matches('[src], [autoplay], [loop]') && !player.querySelector('source'))
assert.equal(listen.querySelector('h1').textContent, tracks[0].title)
const choices = [...listen.querySelectorAll('.tracks button')]
assert.deepEqual(
  choices.map((b) => b.getAttribute('value')),
  tracks.map((t) => t.id)
)
assert.equal(new Set(tracks.map((t) => t.id)).size, tracks.length)
for (const [i, { id, title, duration }] of tracks.entries()) {
  assert.match(id, /^[a-z0-9-]+$/)
  assert.ok(Number.isFinite(duration) && duration > 0)
  assert.ok(choices[i].textContent.includes(title))
  assert.equal(choices[i].getAttribute('aria-pressed'), String(i === 0))
  assert.ok(files.has('/music/' + id + '.mp3'), id)
  const data = new URL('../.vitepress/theme/waveforms/' + id + '.json', import.meta.url)
  const levels = JSON.parse(readFileSync(data, 'utf8'))
  assert.equal(levels.length, 768)
  assert.ok(levels.every((n) => Number.isInteger(n) && n >= 0 && n <= 100))
}
assert.deepEqual(
  [...listen.querySelectorAll('#views button')].map((button) => button.getAttribute('value')),
  scenes.map(({ id }) => id)
)
assert.ok(listen.querySelector('#play[aria-label="播放"]') && listen.querySelector('#seek'))
assert.ok(!read('/feed.xml').includes('/listen/'))
const { pathname: markPath, search: iconVersion } = new URL(mark, origin)
assert.match(iconVersion, /^\?v=\d+$/)
const icon = parseHTML(read(markPath)).document
const initial = icon.querySelector('defs #sola')?.getAttribute('d')
const favicon = icon.querySelector('svg > path')?.getAttribute('d')
assert.ok(initial && favicon && initial !== favicon, 'Expected full and small S artwork')
const ico = readFileSync(join(root, 'favicon.ico'))
assert.deepEqual(ico.subarray(0, 6), Buffer.from([0, 0, 1, 0, 3, 0]), 'Expected a three-image ICO')
const sizes = new Set()
for (let i = 0; i < ico.readUInt16LE(4); i++) {
  const entry = 6 + i * 16
  sizes.add(ico[entry])
  assert.equal(ico[entry], ico[entry + 1], 'Non-square favicon')
  const length = ico.readUInt32LE(entry + 8)
  assert.ok(length && ico.readUInt32LE(entry + 12) + length <= ico.length, 'Truncated ICO')
}
assert.deepEqual(sizes, new Set([16, 32, 48]))
const touch = sharp(join(root, 'apple-touch-icon.png'))
const { format, width, height } = await touch.metadata()
assert.deepEqual([format, width, height], ['png', 180, 180])
assert.ok((await touch.stats()).isOpaque, 'Transparent touch icon')
const study = '/notes/airship.html'
const sunset = '/notes/sunset.html'
const agent = 'Codex（AI Agent）'
const agentNotes = [...pages.keys()].filter((file) =>
  pages.get(file).querySelector('.vp-doc .byline')?.textContent.includes(agent)
)
assert.ok(agentNotes.includes(study) && agentNotes.includes(sunset))
const stories = home.querySelectorAll('a.story')
assert.ok(stories.length)
const gradients = new Set()
for (const story of stories) {
  const cover = story.querySelector('svg.cover[data-theme]')
  assert.equal(cover?.getAttribute('aria-hidden'), 'true', story.getAttribute('href'))
  assert.doesNotMatch(cover.outerHTML, /NaN|Infinity|undefined/)
  for (const gradient of cover.querySelectorAll('defs [id]')) {
    assert.ok(!gradients.has(gradient.id), 'Duplicate gradient ' + gradient.id)
    gradients.add(gradient.id)
  }
  if (agentNotes.includes(story.getAttribute('href')))
    assert.equal(story.querySelector('span.credit')?.textContent, agent)
}
const css = read(
  home.querySelector('link[href^="/assets/style."][href$=".css"]').getAttribute('href')
)
const unchecked = new Set(Object.keys(panoramas))
for (const season of seasonIds) {
  for (const name of ['motion', 'flags', 'layers']) {
    const asset = airAsset(name, season)
    assert.ok(files.has(new URL(asset, origin).pathname), asset)
  }
  for (const { id } of scenes) {
    for (const phase of ['day', 'dusk', 'night']) {
      const image = sceneImage(phase, id, false, season)
      const thumbnail = sceneImage(phase, id, true, season)
      assert.ok(css.includes(image), image)
      // Check the approved final image without needing any private source files.
      const name = new URL(image, origin).pathname.slice(1)
      assert.ok(unchecked.delete(name), 'Missing or repeated panorama ' + name)
      const bytes = readFileSync(join(root, name))
      assert.equal(createHash('sha256').update(bytes).digest('hex'), panoramas[name], name)
      // The release job derives each thumbnail URL from the compiled stylesheet.
      assert.equal(thumbnail, '/scenes' + image)
      assert.ok(files.has(new URL(thumbnail, origin).pathname), thumbnail)
    }
  }
}
assert.deepEqual([...unchecked], [], 'Unreferenced panorama hashes')
// Bind both derivatives to the approved originals without another per-file manifest.
const names = Object.keys(panoramas).sort()
assert.deepEqual(
  Object.keys(previews).sort(),
  names.map((name) => '/' + name)
)
const variants = createHash('sha256')
for (const name of names) {
  const compact = readFileSync(join(root, 'compact', name))
  const preview = previews['/' + name]
  assert.match(preview, /^data:image\/webp;base64,[A-Za-z0-9+/]+=*$/, name)
  const tiny = Buffer.from(preview.split(',')[1], 'base64')
  for (const [data, size] of [
    [compact, 1728],
    [tiny, 48]
  ]) {
    const { format, width, height } = await sharp(data).metadata()
    assert.deepEqual([format, width, height], ['webp', size, size / 3], name)
  }
  variants.update(name).update(panoramas[name]).update(compact).update(preview)
}
assert.equal(
  variants.digest('hex'),
  '4e3f276f3d9ecffc0c317c4cfee5ca590916021d33d074bdc0980ce393f80aa4',
  'Panoramas changed. Refresh the compact images, previews and their shared digest.'
)
assert.ok(home.querySelector('button.scenes'))
assert.ok(home.querySelector('.panorama[aria-hidden=true] canvas'))
assert.equal(home.querySelectorAll('h1').length, 1)
assert.equal(home.querySelector('.hero h1.intro')?.textContent.trim(), 'sola')
assert.ok(home.querySelector('.hero h1 svg[aria-hidden=true] path'))
assert.ok(!home.querySelector('.intro :is(button, a, dialog), #about-title'))
assert.deepEqual(
  [...home.querySelectorAll('#apps .app-card')].map((a) => a.getAttribute('href')),
  apps.map((app) => app.url)
)
const repoLinks = (doc, selector) =>
  [...doc.querySelectorAll(selector)].map((a) => a.getAttribute('href'))
assert.deepEqual(
  repoLinks(home, '.tool'),
  featuredTools.slice(0, 3).map((p) => github + '/' + p.repo)
)
const projectPage = pages.get('/projects/index.html')
assert.equal(Boolean(projectPage), projects.length > 0)
assert.equal(Boolean(home.querySelector('nav a[href="/projects/"]')), Boolean(projectPage))
assert.equal(read('/sitemap.xml').includes('/projects/'), Boolean(projectPage))
if (projectPage) {
  assert.deepEqual(
    repoLinks(projectPage, '.project-grid h2 a'),
    projects.map((p) => github + '/' + p.repo)
  )
  assert.ok(projects.every((p, i) => i === 0 || p.stars <= projects[i - 1].stars))
} else {
  assert.ok(!home.querySelector('section[aria-label="精选开源"]'))
  assert.ok(!home.querySelector('meta[name=description]').getAttribute('content').includes('开源'))
}
assert.ok(!home.querySelector('.shelf'))
assert.ok(pages.get(guide).querySelector('.shelf'))
for (const [file, doc] of pages) {
  const url = origin + file.replace(/\/index\.html$/, '/')
  if (doc === home) assert.equal(doc.title, 'Sola', file)
  else assert.match(doc.title, /^.+ \| Sola$/, file)
  for (const selector of [
    'meta[property="og:site_name"]',
    'meta[name=apple-mobile-web-app-title]',
    'meta[name=application-name]'
  ])
    assert.equal(doc.querySelector(selector)?.getAttribute('content'), 'Sola', file + selector)
  const href = (selector) => doc.querySelector(selector)?.getAttribute('href')
  assert.equal(href('link[rel=icon][type="image/svg+xml"]'), mark, file)
  assert.equal(href('link[rel=icon][type="image/x-icon"]'), '/favicon.ico' + iconVersion, file)
  assert.equal(href('link[rel=apple-touch-icon]'), '/apple-touch-icon.png' + iconVersion, file)
  if (file !== '/404.html')
    assert.equal(doc.querySelector('link[rel=canonical]')?.getAttribute('href'), url, file)
  assert.deepEqual(
    Array.from(doc.querySelectorAll('meta[name=author]'), (tag) => tag.getAttribute('content')),
    [agentNotes.includes(file) ? agent : 'Sola'],
    file
  )
  if (file !== '/404.html') {
    const logo = doc.querySelector('header a.logo[href="/"]')
    assert.equal(logo?.getAttribute('aria-label'), 'Sola，返回首页', file)
    assert.equal(logo.textContent.trim(), '', file)
    assert.equal(
      logo.querySelector('svg[aria-hidden=true] use')?.getAttribute('href'),
      mark + '#sola',
      file
    )
    assert.equal(doc.querySelector('header .gh')?.getAttribute('href'), github, file)
    assert.ok(repoLinks(doc, 'footer a').includes(github), file)
    assert.match(doc.querySelector('footer')?.textContent ?? '', /Sola/, file)
  }
  const old = legacy[file]
  if (old) {
    const ids = Array.from(doc.querySelectorAll('.vp-doc :is(h1,h2,h3,h4,h5,h6)[id]'), (h) => h.id)
    assert.deepEqual(
      ids.filter((id) => old.includes(id)),
      old,
      'legacy headings ' + file
    )
  }
  for (const element of doc.querySelectorAll('a[href], img[src], script[src], link[href]')) {
    const href = element.getAttribute('href') ?? element.getAttribute('src')
    if (element.localName === 'img' && legacyImages[href]) {
      const size = ['width', 'height'].map((key) => Number(element.getAttribute(key)))
      assert.deepEqual(size, legacyImages[href], href)
    }
    const target = new URL(href, url)
    if (target.origin !== origin) continue
    const path = resolveFile(decodeURIComponent(target.pathname))
    assert.ok(files.has(path), file + ' → ' + href)
    if (target.hash)
      assert.ok(
        pages.get(path)?.getElementById(decodeURIComponent(target.hash.slice(1))),
        file + ' → ' + href
      )
  }
}
const archive = pages.get('/guide/index.html')
const urls = Array.from(archive.querySelectorAll('.year a'), (a) => a.getAttribute('href'))
const rss = read('/feed.xml')
const feed = new DOMParser().parseFromString(rss, 'text/xml')
assert.equal(feed.querySelector('channel > title')?.textContent, 'Sola')
const sitemap = read('/sitemap.xml')
const vue = '/FrontEnd/Framework/Vue2.6.x/reactivePatch.html'
const tapable = '/FrontEnd/Engineering/webpack/tapable.html'
const reflect = '/FrontEnd/Javascript/ECMA/reflect_set.html'
for (const note of [study, sunset]) {
  assert.ok(repoLinks(home, '.making').includes(note), note)
  assert.ok(urls.includes(note) && pages.has(note), note)
  assert.ok(rss.includes('<link>' + origin + note + '</link>'))
  assert.ok(sitemap.includes('<loc>' + origin + note + '</loc>'))
  const credit = pages.get(note).querySelector('.vp-doc h1 + .byline')?.textContent
  assert.ok(credit?.includes(agent) && credit.includes('Sola'), note)
  assert.ok(
    rss
      .split('<item>')
      .some(
        (item) =>
          item.includes('<link>' + origin + note + '</link>') &&
          item.includes('<dc:creator>' + agent + '</dc:creator>')
      )
  )
}
assert.ok(archive.querySelector('.filters').textContent.includes('文中演示'))
assert.ok(pages.get(sunset).querySelector('.sunset-study canvas'))
assert.equal(pages.get(sunset).querySelectorAll('.sun-cue').length, 3)
assert.ok(pages.get(sunset).querySelector('a[href="/?scene=headland"]'))
const excerpt = listen.querySelector('.listening article')
assert.equal(excerpt?.querySelector('a')?.getAttribute('href'), sunset)
const paragraphs = [...excerpt.querySelectorAll('p')].map((p) => p.textContent.trim())
assert.ok(
  paragraphs.length && paragraphs.every((p) => p && pages.get(sunset).body.textContent.includes(p)),
  'The listening room should include the published sunset excerpt'
)
assert.ok(pages.get(reflect).querySelector('.reflect-study input'))
for (const path of [vue, tapable]) assert.ok(pages.get(path).querySelector('.code-study .controls'))
assert.equal(pages.get(study).querySelectorAll('.prop-study canvas').length, 2)
assert.ok(pages.get(study).querySelector('a[href="/?scene=air"]'))
assert.ok(!read('/index.html').includes('/notes/air/'), 'No study textures on the homepage')
// Check links from the actual lazy-loaded search index, including translated
// headings and legacy anchors which may differ from VitePress's default slugs.
const searchFile = Array.from(files).find((file) => /\/search\.data\.[^/]+\.js$/.test(file))
assert.ok(searchFile, 'Missing search index')
const { data: entries } = await import(pathToFileURL(join(root, searchFile)))
const indexed = new Set(entries.map((entry) => entry.url))
for (const url of indexed) {
  const target = new URL(url, origin)
  const doc = pages.get(resolveFile(decodeURIComponent(target.pathname)))
  assert.ok(doc, 'Search result ' + url)
  if (target.hash) assert.ok(doc.getElementById(decodeURIComponent(target.hash.slice(1))), url)
}
for (const note of agentNotes)
  for (const el of pages.get(note).querySelectorAll('.vp-doc h2[id]'))
    assert.ok(indexed.has(note + '#' + el.id), 'Missing search section ' + el.id)
const search = createRetriever(entries)
const byAuthor = search('Codex')
assert.deepEqual(new Set(byAuthor.map((item) => item.url)), new Set(agentNotes))
assert.ok(byAuthor.every((item) => item.author === agent && item.preview !== agent))
assert.ok(entries.every((entry) => !entry.text.includes('$frontmatter')))
for (const [question, url, excerpt] of [
  ['Vue 改了 class，DOM 何时更新？', vue, 'Watcher'],
  ['瀑布钩子会传递什么？', tapable + '#applypluginswaterfall', 'args[0]'],
  ['桨叶之间的云为什么会动？', study + '#让桨叶之间留空', 'WebGL'],
  ['日落', sunset + '#半轮太阳', '0.76'],
  ['两次赋值', vue, 'Watcher'],
  ['返回值会传给下一个回调吗？', tapable, 'BailResult'],
  ['赋值给代理，哪个对象会改变？', reflect, 'receiver']
]) {
  const [first] = search(question)
  assert.equal(first?.url, url, question)
  assert.ok(first.preview.includes(excerpt), question)
}
for (const path of Object.keys(legacy)) {
  const listed = !pages.get(path).querySelector('meta[name=robots][content=noindex]')
  assert.equal(urls.includes(path), listed, path)
  assert.equal(rss.includes('<link>' + origin + path + '</link>'), listed, path)
  assert.equal(sitemap.includes('<loc>' + origin + path + '</loc>'), listed, path)
}
const years = new Set(
  Array.from(archive.querySelectorAll('time'), (el) => el.getAttribute('datetime').slice(0, 4))
)
for (const y of ['2018', '2019', '2020', '2026']) assert.ok(years.has(y), y)
const problems = Array.from(
  pages.get(guide).querySelectorAll('.vp-doc tbody tr td:first-child'),
  (td) => td.textContent.trim()
).filter((s) => /^\d+$/.test(s))
assert.equal(problems.length, 100)
assert.equal(new Set(problems).size, 100)
assert.ok(problems.includes('78'))
console.log(
  'Checked ' +
    pages.size +
    ' pages, ' +
    urls.length +
    ' published articles, ' +
    Object.values(legacy).flat().length +
    ' legacy headings, internal links, RSS, sitemap and 100 unique problems.'
)
