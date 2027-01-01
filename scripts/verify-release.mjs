import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as sleep } from 'node:timers/promises'
import tracks from './tracks.json' with { type: 'json' }
import { airAsset, seasonIds } from './scene-assets.mjs'

const [target, directory, ...extra] = process.argv.slice(2)
if (!['oss', 'pages'].includes(target) || extra.length) {
  console.error('Usage: node scripts/verify-release.mjs oss|pages [directory]')
  process.exit(1)
}
const pages = target === 'pages'
const origin = pages ? 'https://blog.nicelittle.app' : 'https://blog.solaz.top'
const root =
  directory ?? join(import.meta.dirname, '../.vitepress', pages ? 'pages-mirror' : 'dist')
const read = (path) => readFileSync(join(root, path.split('?')[0]))

// Probe the same hashed bundles and versioned scene URLs that visitors request.
const home = read('/index.html').toString()
const mark = home.match(/href="(\/mark\.svg\?v=\d+)"/)?.[1]
const favicon = home.match(/href="(\/favicon\.ico\?v=\d+)"/)?.[1]
const touch = home.match(/href="(\/apple-touch-icon\.png\?v=\d+)"/)?.[1]
if (!mark || !favicon || !touch) throw new Error('Missing versioned site icon in index.html')
const css = home.match(/href="(\/assets\/style\.[\w-]+\.css)"/)?.[1]
const app = home.match(/src="(\/assets\/app\.[\w-]+\.js)"/)?.[1]
if (!css || !app) throw new Error('Missing VitePress stylesheet or app in index.html')
// Publish checks out scripts/ only. check-site verifies these URLs against the
// theme before the build artifacts are uploaded.
const scenes = read(css)
  .toString()
  .match(/\/(?:day|dusk|night)-[\w-]+\.webp(?:\?v=\d+)?/g)
if (!scenes?.some((path) => path.startsWith('/dusk-')))
  throw new Error('Missing dusk hero images in ' + css)
const retired = new Set(pages ? ['/marks/', '/scenes/', '/scenes/blender/'] : [])
const paths = new Set([
  '/',
  '/guide/',
  '/listen/',
  ...tracks.map(({ id }) => '/music/' + id + '.mp3'),
  '/notes/airship.html',
  '/notes/sunset.html',
  '/FrontEnd/Javascript/ECMA/reflect_set.html',
  '/feed.xml',
  '/sitemap.xml',
  '/robots.txt',
  ...retired,
  mark,
  favicon,
  touch,
  css,
  app,
  ...seasonIds.flatMap((season) =>
    ['motion', 'layers', 'flags'].map((part) => airAsset(part, season))
  ),
  ...scenes.flatMap((image) => [image, '/compact' + image, '/scenes' + image])
])

// Check a seek into the track, not just a prefix that a stale cache could serve.
async function verifySeek(url, expected) {
  const start = Math.floor(expected.length / 2)
  const end = Math.min(start + 1023, expected.length - 1)
  const response = await fetch(url, {
    headers: { Range: `bytes=${start}-${end}`, 'Accept-Encoding': 'identity' },
    redirect: 'manual',
    signal: AbortSignal.timeout(20_000)
  })
  const body = Buffer.from(await response.arrayBuffer())
  if (response.status === 200 && body.equals(expected)) {
    console.warn(`${url}: CDN ignored Range. Check playback and seeking in a browser.`)
    return
  }
  if (
    response.status !== 206 ||
    response.headers.get('content-range') !== `bytes ${start}-${end}/${expected.length}` ||
    !body.equals(expected.subarray(start, end + 1))
  ) {
    throw new Error(`Invalid audio range response (HTTP ${response.status})`)
  }
}

async function verify(path) {
  const file = path.endsWith('/') ? path + 'index.html' : path
  const expected = retired.has(path) ? null : read(file)
  const url = origin + (pages ? path.replace(/\.html$/, '') : path)
  if (expected && file.endsWith('.html')) {
    if (/<meta name="robots" content="(?:noindex|none)\b/i.test(expected))
      throw new Error(file + ' should be indexable in the production build')
    const canonicals = expected.toString().match(/<link rel="canonical"[^>]*>/g)
    if (canonicals?.length !== 1 || !canonicals[0].includes(`href="${url}"`)) {
      throw new Error('Expected a self-referencing canonical on ' + url)
    }
  }
  for (let attempt = 0; ; attempt++) {
    try {
      const response = await fetch(url, { redirect: 'manual', signal: AbortSignal.timeout(20_000) })
      // fetch decodes CDN compression before we compare the bytes.
      const actual = Buffer.from(await response.arrayBuffer())
      if (retired.has(path)) {
        const location = response.headers.get('location')
        if (response.status !== 302 || !location || new URL(location, url).href !== origin + '/')
          throw new Error('Expected a redirect to the homepage')
        return
      }
      if (response.status !== 200) throw new Error('HTTP ' + response.status)
      const robots = response.headers.get('x-robots-tag') || ''
      const mime = response.headers.get('content-type')?.split(';')[0].trim()
      if (file.endsWith('.html') && mime !== 'text/html') throw new Error('HTML served as ' + mime)
      if (file.endsWith('.js') && !['application/javascript', 'text/javascript'].includes(mime))
        throw new Error('JavaScript served as ' + mime)
      if (file.endsWith('.css') && mime !== 'text/css') throw new Error('CSS served as ' + mime)
      if (file.endsWith('.mp3') && mime !== 'audio/mpeg') throw new Error('MP3 served as ' + mime)
      if (file === mark && mime !== 'image/svg+xml') throw new Error('SVG served as ' + mime)
      if (file === favicon && !['image/x-icon', 'image/vnd.microsoft.icon'].includes(mime))
        throw new Error('ICO served as ' + mime)
      if (file === touch && mime !== 'image/png') throw new Error('PNG served as ' + mime)
      if (file.includes('.webp') && mime !== 'image/webp') throw new Error('WebP served as ' + mime)
      if (!actual.equals(expected)) throw new Error('Content differs from the built release')
      if (/\b(noindex|none)\b/i.test(robots)) {
        // A revalidated Pages asset can retain the old noindex header after a
        // 304. Check the current rule on a fresh cache key for identical media.
        // HTML, robots.txt, feeds and sitemaps must pass at their public URL.
        if (!pages || !/\.(?:ico|svg|png|webp|mp3)(?:\?|$)/.test(file)) {
          throw new Error('Unexpected X-Robots-Tag: ' + robots)
        }
        const probe = new URL(url)
        probe.searchParams.set('verify', process.env.GITHUB_RUN_ID || String(Date.now()))
        const fresh = await fetch(probe, {
          redirect: 'manual',
          signal: AbortSignal.timeout(20_000)
        })
        const bytes = Buffer.from(await fresh.arrayBuffer())
        if (fresh.status !== 200 || !bytes.equals(expected))
          throw new Error('Fresh media differs from the built release')
        if (/\b(noindex|none)\b/i.test(fresh.headers.get('x-robots-tag') || ''))
          throw new Error('Unexpected noindex on fresh media')
        console.warn(`${url}: cached ${robots}, verified fresh media and headers`)
      }
      if (file.endsWith('.mp3')) await verifySeek(url, expected)
      return
    } catch (error) {
      if (attempt === 6) throw new Error(url + ': ' + error.message, { cause: error })
      const delay = 2 ** (attempt + 1)
      console.warn(`${url}: ${error.message}. Retrying in ${delay}s`)
      await sleep(delay * 1000)
    }
  }
}

// Limit simultaneous image and audio downloads on each host.
const queue = paths.values()
await Promise.all(
  Array.from({ length: 8 }, async () => {
    for (const path of queue) await verify(path)
  })
)
console.log(`Verified ${paths.size} URLs on ${origin} against ${root}.`)
