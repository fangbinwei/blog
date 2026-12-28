import assert from 'node:assert/strict'
import tracks from './tracks.json' with { type: 'json' }
import { readFile } from 'node:fs/promises'
import { parseHTML } from 'linkedom'
import { projects } from '../.vitepress/theme/site.js'
import { scenes, sceneImage, motionSheet } from '../.vitepress/theme/scenes.mjs'
import legacy from '../tests/legacy.json' with { type: 'json' }

// Exercise the actual Pages router, including its extensionless redirects.
async function request(path, status = 200) {
  const response = await fetch('http://127.0.0.1:8789' + path, { redirect: 'manual' })
  assert.equal(response.status, status, path)
  assert.match(response.headers.get('x-robots-tag') || '', /noindex/, path)
  return response
}

for (const path of ['/', '/listen/', '/guide/', '/feed.xml', '/sitemap.xml', '/scenes/']) {
  await (await request(path)).arrayBuffer()
}
for (const { id } of scenes) {
  for (const phase of ['day', 'dusk', 'night']) {
    for (const path of [sceneImage(phase, id), sceneImage(phase, id, true)]) {
      const response = await request(path)
      assert.match(response.headers.get('content-type') || '', /^image\/webp\b/, path)
      const data = Buffer.from(await response.arrayBuffer())
      assert.equal(data.toString('ascii', 8, 12), 'WEBP', path)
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
  const path = name === 'motion' ? motionSheet.url : `/air-${name}.webp`
  const bytes = Buffer.from(await (await request(path)).arrayBuffer())
  assert.equal(bytes.toString('ascii', 8, 12), 'WEBP', path)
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
// The mark comparison is self-contained, including the production signature and all eight skies.
const marks = parseHTML(await (await request('/marks/')).text()).document
for (const id of ['fold', 'turn', 'swallow', 'flight', 'cap', 'crescent'])
  assert.ok(marks.querySelector('defs #' + id + ' path'), id)
const signature = marks.querySelector('.sign svg path')?.getAttribute('d')
assert.ok(signature)
assert.equal(marks.querySelector('header .brand').textContent.trim(), '')
const skies = JSON.parse(marks.querySelector('#landscapes').textContent)
assert.deepEqual(
  skies.map((scene) => scene.id),
  scenes.map((scene) => scene.id)
)
for (const scene of skies)
  for (const phase of ['day', 'night'])
    assert.equal(Buffer.from(scene[phase], 'base64').toString('ascii', 8, 12), 'WEBP')
// The portable HTML must include both lighting passes and both original paintings.
const study = await (await request('/scenes/blender/')).text()
const { document: gallery } = parseHTML(study)
assert.ok(gallery.querySelector('header .logo svg #sola'))
assert.equal(gallery.querySelector('header .logo').textContent.trim(), '头图预览')
assert.equal(
  gallery.querySelector('#overlay').content.querySelector('.copy svg path')?.getAttribute('d'),
  signature
)
for (const scene of ['rail', 'air']) {
  const activeLayer = scene === 'rail' ? 'paint' : 'render'
  for (const layer of ['render', 'paint']) {
    for (const time of ['day', 'night']) {
      const path =
        layer === activeLayer
          ? `.vitepress/pages-mirror/${time}-${scene}.webp`
          : `design/studies/${time}-${scene}${layer === 'paint' ? '-paint' : ''}.webp`
      const image = gallery.querySelector(`#${scene} .${layer} img.${time}`)
      const bytes = await readFile(new URL('../' + path, import.meta.url), 'base64')
      assert.ok(image?.getAttribute('src') === 'data:image/webp;base64,' + bytes, path)
    }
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
  const { document } = parseHTML(await (await request(clean)).text())
  assert.equal(
    document.querySelector('link[rel=canonical]')?.getAttribute('href'),
    'https://blog.solaz.top' + oldPath
  )
  for (const id of anchors) assert.ok(document.getElementById(id), oldPath + '#' + id)
}
console.log('Pages mirror checked: noindex, static files, 404, legacy redirects and anchors.')
