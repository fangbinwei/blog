import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { parseHTML } from 'linkedom'
import { scenes } from '../.vitepress/theme/scenes.mjs'

// Reuse the exact signature and insignia from the checked build. No user preferences or network
// are needed to preview the four scenes after downloading the comparison.
export async function buildMarks(output) {
  const read = (path, encoding = 'utf8') => readFile(new URL(path, output), encoding)
  const { document: home } = parseHTML(await read('index.html'))
  const { document: icon } = parseHTML(await read('mark.svg'))
  const signature = home.querySelector('.intro svg').outerHTML
  const swallow = icon.querySelector('#swallow').outerHTML
  const skies = await Promise.all(
    scenes.map(async ({ id, title, orbit }) => ({
      id,
      title,
      x: orbit[0] * 100,
      y: orbit[1] * 100,
      day: await read('day-' + id + '.webp', 'base64'),
      night: await read('night-' + id + '.webp', 'base64')
    }))
  )
  const font = '../node_modules/@fontsource-variable/plus-jakarta-sans/'
  const asset = (path, encoding = 'utf8') => readFile(new URL(path, import.meta.url), encoding)
  const html = (await asset('../design/marks.html'))
    .replace('<!--signature-->', signature)
    .replace('<!--swallow-->', swallow)
    .replace(
      '<!--landscapes-->',
      '<script type="application/json" id="landscapes">' +
        JSON.stringify(skies).replaceAll('<', '\\u003c') +
        '</script>'
    )
    .replace(
      '<!--license-->',
      '<script type="text/plain">' + (await asset(font + 'LICENSE')) + '</script>'
    )
    .replace(
      'FONT_DATA',
      await asset(font + 'files/plus-jakarta-sans-latin-wght-normal.woff2', 'base64')
    )
  await mkdir(new URL('marks/', output), { recursive: true })
  await writeFile(new URL('marks/index.html', output), html)
}
