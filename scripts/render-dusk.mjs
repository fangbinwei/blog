// Optional art tool. Run with VitePress dev on localhost and Playwright Chromium.
// node scripts/render-dusk.mjs http://127.0.0.1:5173 [path-to-playwright-core]
import { createRequire } from 'node:module'
import { writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { scenes } from '../.vitepress/theme/scenes.mjs'
import { skyProgress } from '../.vitepress/theme/sunCycle.mjs'

const { chromium } = createRequire(import.meta.url)(process.argv[3] || 'playwright')
const base = new URL(process.argv[2] || 'http://127.0.0.1:5173')
if (!['localhost', '127.0.0.1'].includes(base.hostname))
  throw Error('Use a local VitePress dev server')
const moduleUrl = '/@fs' + fileURLToPath(new URL('../.vitepress/theme/trail.js', import.meta.url))
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] })
try {
  const page = await browser.newPage()
  await page.route(base.href, (route) =>
    route.fulfill({ contentType: 'text/html', body: '<!doctype html>' })
  )
  await page.goto(base.href)
  for (const scene of scenes) {
    const frames = await page.evaluate(
      async ({ moduleUrl, scene, progress }) => {
        const { createTrail } = await import(moduleUrl)
        const image = new Image()
        image.src = '/day-' + scene.id + '.webp'
        await image.decode()
        const canvas = document.createElement('canvas')
        canvas.width = image.naturalWidth
        canvas.height = image.naturalHeight
        const trail = createTrail(canvas, scene)
        trail.prepareSky()
        const deadline = performance.now() + 10000
        while (!trail.skyReady) {
          if (performance.now() > deadline) throw Error('Missing textures: ' + scene.id)
          await new Promise((resolve) => requestAnimationFrame(resolve))
        }
        // Use the same mesh, cloud and ridge masks as the live crossing.
        trail.draw(0, progress, { x: 0, y: 0, zoom: 0 }, false, true)
        const thumb = document.createElement('canvas')
        thumb.width = 480
        thumb.height = 240
        const ctx = thumb.getContext('2d')
        ctx.imageSmoothingQuality = 'high'
        ctx.drawImage(canvas, -220, 0, 720, 240)
        const frames = [canvas.toDataURL('image/webp', 0.925), thumb.toDataURL('image/webp', 0.87)]
        trail.dispose()
        return frames
      },
      { moduleUrl, scene, progress: skyProgress.dusk }
    )
    for (const [i, dir] of ['', 'scenes/'].entries()) {
      const path = new URL(
        '../content/public/' + dir + 'dusk-' + scene.id + '.webp',
        import.meta.url
      )
      const bytes = Buffer.from(frames[i].split(',')[1], 'base64')
      if (bytes.toString('ascii', 8, 12) !== 'WEBP' || bytes.length < 3000)
        throw Error('Invalid render ' + path)
      await writeFile(path, bytes)
      console.log(path.pathname, bytes.length)
    }
  }
} finally {
  await browser.close()
}
