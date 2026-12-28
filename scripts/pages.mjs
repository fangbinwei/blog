import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { parseHTML } from 'linkedom'
import { projects } from '../.vitepress/theme/site.js'
import { buildMarks } from './marks.mjs'
import { publicFiles } from './public-files.mjs'

// Mirror only. Keep preview-specific headers out of normal OSS builds.
const output = new URL('../.vitepress/pages-mirror/', import.meta.url)
await rm(output, { recursive: true, force: true })
await cp(new URL('../.vitepress/dist/', import.meta.url), output, { recursive: true })
// Both downloadable studies use the same lettering as the checked homepage.
const { document: home } = parseHTML(await readFile(new URL('index.html', output), 'utf8'))
const { document: icon } = parseHTML(await readFile(new URL('mark.svg', output), 'utf8'))
const signature = home.querySelector('.intro svg').outerHTML
await cp(new URL('../design/scenes.html', import.meta.url), new URL('scenes/index.html', output))
await buildMarks(output, signature, icon.querySelector('#swallow').outerHTML)
// Keep the two Blender studies isolated from the homepage and its scene preferences.
// Inline the original assets, too, so the comparison works as one offline HTML file.
const studies = new URL('../design/studies/index.html', import.meta.url)
let html = (await readFile(studies, 'utf8'))
  .replace('<!--initial-->', icon.querySelector('#sola').outerHTML)
  .replace('<!--signature-->', signature)
const types = { webp: 'image/webp', svg: 'image/svg+xml', woff2: 'font/woff2' }
const assets = new Set(html.match(/\.{1,2}\/[^"'()\s]+\.(?:webp|svg|woff2)/g))
const publicPath = '../../content/public/'
for (const path of assets) {
  const entry = path.startsWith(publicPath)
    ? new URL(path.slice(publicPath.length), output)
    : new URL(path, studies)
  const data = await readFile(entry, 'base64')
  html = html.replaceAll(path, `data:${types[path.split('.').at(-1)]};base64,${data}`)
}
await mkdir(new URL('scenes/blender/', output), { recursive: true })
await writeFile(new URL('scenes/blender/index.html', output), html)
await writeFile(new URL('_headers', output), '/*\n  X-Robots-Tag: noindex\n')
if (!projects.length) {
  // Retired Pages URLs can still serve cached HTML after the file is removed.
  await writeFile(new URL('_redirects', output), '/projects / 302\n/projects/* / 302\n')
}
publicFiles(fileURLToPath(output))
