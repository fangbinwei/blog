import { cp, rm, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { projects } from '../.vitepress/theme/site.js'
import { publicFiles } from './public-files.mjs'

// Mirror only. Keep preview-specific headers out of normal OSS builds.
const output = new URL('../.vitepress/pages-mirror/', import.meta.url)
await rm(output, { recursive: true, force: true })
await cp(new URL('../.vitepress/dist/', import.meta.url), output, { recursive: true })
await writeFile(new URL('_headers', output), '/*\n  X-Robots-Tag: noindex\n')

// Retire the exact gallery routes, preserving /scenes/*.webp for the scene picker.
const retired = ['/marks', '/scenes', '/scenes/blender'].flatMap((base) =>
  ['', '/', '/index', '/index.html'].map((suffix) => base + suffix)
)
if (!projects.length) retired.push('/projects', '/projects/*')
await writeFile(new URL('_redirects', output), retired.map((path) => path + ' / 302\n').join(''))
publicFiles(fileURLToPath(output))
