import { readFileSync, readdirSync } from 'node:fs'
import { join, relative } from 'node:path'
import { parseHTML } from 'linkedom'

// Publish rendered images and client shaders. Keep authoring files out of both deployments.
const source =
  /\.(?:blend\d*|py[co]?|glb|gltf|obj|mtl|fbx|dae|stl|ply|3ds|usd[acz]?|drc|map)(?:\.(?:gz|br|zip))?$/i
const directive = /(?:\/\/|\/\*)[#@][ \t]*sourceMappingURL\s*=\s*[^\s"'<>\\*]+[ \t]*(?:\*\/|$)/m

function hasSourceMap(text, path) {
  if (!text.includes('sourceMappingURL')) return false
  if (!/\.html$/i.test(path)) return directive.test(text)
  // The webpack articles show real directives in code examples.
  const { document } = parseHTML(text)
  return [...document.querySelectorAll('script, style')].some((tag) =>
    directive.test(tag.textContent)
  )
}

export function publicFiles(root) {
  const files = new Set()
  for (const entry of readdirSync(root, { recursive: true, withFileTypes: true })) {
    if (entry.isDirectory()) continue
    const file = join(entry.parentPath, entry.name)
    const path = '/' + relative(root, file).replaceAll('\\', '/')
    if (/\/maintenance\.local\.(?:md|html)$/i.test(path))
      throw Error('Unexpected local maintenance notes: ' + path)
    if (/^\/(marks|scenes)(?:\/.*)?\.html$/i.test(path))
      throw Error('Unexpected gallery page: ' + path)
    if (entry.isSymbolicLink() || source.test(path)) throw Error('Unexpected public asset: ' + path)
    if (!entry.isFile()) continue
    if (/\.(?:[cm]?js|css|html)$/i.test(path)) {
      const text = readFileSync(file, 'utf8')
      if (hasSourceMap(text, path)) throw Error('Public source map directive: ' + path)
      if (/data:model\/gltf(?:-binary|\+json)[;,]/i.test(text))
        throw Error('Embedded 3D model: ' + path)
    }
    files.add(path)
  }
  return files
}
