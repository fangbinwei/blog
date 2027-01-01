import assert from 'node:assert/strict'
import tracks from './tracks.json' with { type: 'json' }
import { readFile, readdir } from 'node:fs/promises'
import { DOMParser, parseHTML } from 'linkedom'
import { projects } from '../.vitepress/theme/site.js'
import {
  scenes,
  sceneImage,
  motionSheet,
  seasonIds,
  airAsset
} from '../.vitepress/theme/scenes.mjs'
import legacy from '../tests/legacy.json' with { type: 'json' }

const origin = 'https://blog.nicelittle.app'

// Exercise the actual Pages router, including its extensionless redirects.
async function request(path, status = 200) {
  const response = await fetch('http://127.0.0.1:8789' + path, { redirect: 'manual' })
  assert.equal(response.status, status, path)
  assert.doesNotMatch(response.headers.get('x-robots-tag') || '', /\b(noindex|none)\b/i, path)
  return response
}

// Keep the same article inventory and archive policy, using Pages' own public URLs.
const primary = new URL('../.vitepress/dist/', import.meta.url)
const pages = new Map()
const listed = new Set()
function archived(document) {
  return Array.from(document.querySelectorAll('meta[name=robots]')).some((node) =>
    /\b(noindex|none)\b/i.test(node.getAttribute('content') || '')
  )
}
for (const file of await readdir(primary, { recursive: true })) {
  if (!file.endsWith('.html') || file === '404.html') continue
  const path =
    '/' +
    file
      .replaceAll('\\', '/')
      .replace(/(^|\/)index\.html$/, '$1')
      .replace(/\.html$/, '')
  const { document } = parseHTML(await (await request(path)).text())
  const canonical = origin + path
  assert.deepEqual(
    Array.from(document.querySelectorAll('link[rel=canonical]'), (node) =>
      node.getAttribute('href')
    ),
    [canonical],
    path
  )
  const original = parseHTML(await readFile(new URL(file, primary), 'utf8')).document
  assert.equal(archived(document), archived(original), path)
  if (!archived(document)) listed.add(canonical)
  pages.set(path, document)
}
const robots = await (await request('/robots.txt')).text()
assert.ok(robots.includes('Sitemap: ' + origin + '/sitemap.xml'))
async function xml(path) {
  return new DOMParser().parseFromString(await (await request(path)).text(), 'text/xml')
}
const map = await xml('/sitemap.xml')
assert.deepEqual(
  new Set(Array.from(map.querySelectorAll('loc'), (node) => node.textContent)),
  listed
)
const rss = await xml('/feed.xml')
assert.equal(rss.querySelector('channel > link')?.textContent, origin + '/')
const items = rss.querySelectorAll('item')
assert.ok(items.length)
for (const item of items) {
  const link = item.querySelector('link')?.textContent
  assert.ok(listed.has(link), link)
  assert.equal(item.querySelector('guid')?.textContent, link)
}

async function webp(path) {
  const response = await request(path)
  assert.match(response.headers.get('content-type') || '', /^image\/webp\b/, path)
  const data = Buffer.from(await response.arrayBuffer())
  assert.equal(data.toString('ascii', 8, 12), 'WEBP', path)
  return data
}
for (const season of seasonIds) {
  for (const { id } of scenes) {
    for (const phase of ['day', 'dusk', 'night']) {
      const image = sceneImage(phase, id, false, season)
      await webp(image)
      await webp('/compact' + image)
      await webp(sceneImage(phase, id, true, season))
    }
  }
}
for (const { id } of tracks) {
  const path = '/music/' + id + '.mp3'
  const song = await request(path)
  assert.match(song.headers.get('content-type'), /^audio\/mpeg\b/)
  const expected = await readFile(new URL('../content/public' + path, import.meta.url))
  assert.ok(Buffer.from(await song.arrayBuffer()).equals(expected), path)
}
// The shader addresses these sheets in pixels. Check the served WebP dimensions
// and the propeller's alpha channel, which keeps the cloud bank visible.
for (const [name, width, height] of [
  ['motion', motionSheet.width, motionSheet.height],
  ['flags', 160 * 6, 52 * 8],
  ['layers', 736, 656 * 3]
]) {
  for (const season of seasonIds) {
    const path = airAsset(name, season)
    const bytes = await webp(path)
    if (name === 'motion') {
      assert.equal(bytes.toString('ascii', 12, 16), 'VP8X', path)
      assert.ok(bytes[20] & 0x10, 'The propeller needs transparency')
      assert.equal(bytes.readUIntLE(24, 3) + 1, width, path)
      assert.equal(bytes.readUIntLE(27, 3) + 1, height, path)
    } else {
      assert.equal(bytes.toString('ascii', 12, 16), 'VP8 ', path)
      assert.equal(bytes.readUInt16LE(26), width, path)
      assert.equal(bytes.readUInt16LE(28), height, path)
    }
  }
}
for (const base of ['/marks', '/scenes', '/scenes/blender']) {
  for (const suffix of ['', '/', '/index', '/index.html']) {
    const path = base + suffix
    const redirect = await request(path, 302)
    assert.equal(redirect.headers.get('location'), '/', path)
  }
}
if (projects.length) {
  await (await request('/projects/')).text()
} else {
  for (const path of ['/projects', '/projects/', '/projects/index.html']) {
    const redirect = await request(path, 302)
    assert.equal(redirect.headers.get('location'), '/', path)
  }
}
await (await request('/__missing-blog-article__', 404)).text()
for (const [oldPath, anchors] of Object.entries(legacy)) {
  const clean = oldPath.replace(/\.html$/, '')
  const redirect = await request(oldPath, 308)
  assert.equal(redirect.headers.get('location'), clean, oldPath)
  const document = pages.get(clean)
  assert.ok(document, oldPath)
  for (const id of anchors) assert.ok(document.getElementById(id), oldPath + '#' + id)
}
console.log(
  'Pages checked: canonical URLs, sitemap, RSS, archives, static files, 404 and redirects.'
)
