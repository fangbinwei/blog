import { rm, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { build } from 'vitepress'
import { projects } from '../.vitepress/theme/site.js'
import { publicFiles } from './public-files.mjs'

// Compile the local origin into the HTML and VitePress client page data together.
const output = new URL('../.vitepress/pages-mirror/', import.meta.url)
await rm(output, { recursive: true, force: true })
process.env.BLOG_TARGET = 'pages'
await build(fileURLToPath(new URL('../', import.meta.url)), { outDir: fileURLToPath(output) })

// Cloudflare matches absolute header rules by host. Leave the custom domain indexable.
await writeFile(
  new URL('_headers', output),
  `https://sola-sleepwalker.pages.dev/*
  X-Robots-Tag: noindex

https://:version.sola-sleepwalker.pages.dev/*
  X-Robots-Tag: noindex
`
)

// Retire the exact gallery routes, preserving /scenes/*.webp for the scene picker.
const retired = ['/marks', '/scenes', '/scenes/blender'].flatMap((base) =>
  ['', '/', '/index', '/index.html'].map((suffix) => base + suffix)
)
if (!projects.length) retired.push('/projects', '/projects/*')
await writeFile(new URL('_redirects', output), retired.map((path) => path + ' / 302\n').join(''))
publicFiles(fileURLToPath(output))
