import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import sharp from 'sharp'
import { scenes } from '../.vitepress/theme/scenes.mjs'

// Centers in the original camera frames. Keep the mark on the same surface
// in all three light passes. The airship shader reads its hull from this map.
export const placements = {
  headland: {
    x: 2134,
    y: 444,
    width: 33,
    angle: 0,
    ink: '#221d23',
    opacity: { day: 0.38, dusk: 0.4, night: 0.52 }
  },
  summit: {
    x: 1992,
    y: 734,
    width: 46,
    angle: -7,
    ink: '#ffe1b9',
    opacity: { day: 0.42, dusk: 0.31, night: 0.15 }
  },
  air: {
    x: 2088,
    y: 644,
    width: 42,
    angle: 3,
    ink: '#ffdc99',
    opacity: { day: 0.49, dusk: 0.41, night: 0.31 }
  },
  rail: {
    x: 1697,
    y: 512,
    width: 36,
    angle: -2,
    ink: '#ffefc1',
    opacity: { day: 0.6, dusk: 0.47, night: 0.31 }
  }
}

export async function signPanoramas(outDir) {
  const mark = await readFile(new URL('../design/fbw.svg', import.meta.url), 'utf8')
  for (const { id } of scenes) {
    const { x, y, width, angle, ink, opacity } = placements[id]
    const height = Math.round((width * 40) / 61)
    for (const [phase, alpha] of Object.entries(opacity)) {
      const name = phase + '-' + id + '.webp'
      const source = new URL('../content/public/' + name, import.meta.url)
      const art = sharp(await readFile(source))
      const meta = await art.metadata()
      const frameWidth = id === 'rail' ? 2172 : 2700
      if (meta.width !== frameWidth || meta.height !== frameWidth / 3)
        throw Error('Check signature placement for resized panorama: ' + name)

      const stamp = mark.replace(
        'fill="currentColor"',
        `width="${width}" height="${height}" fill="${ink}"`
      )
      const input = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
        <g opacity="${alpha}" transform="translate(32 32) rotate(${angle}) translate(${-width / 2} ${-height / 2})">${stamp}</g>
      </svg>`)
      // Always start from the original. Home, articles, WebGL and the music
      // player all reference this same exported WebP, with no overlay request.
      await art
        .composite([{ input, left: x - 32, top: y - 32 }])
        .webp({ quality: 92, effort: 5 })
        .toFile(join(outDir, name))
    }
  }
}
