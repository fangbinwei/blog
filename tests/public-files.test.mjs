import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { publicFiles } from '../scripts/public-files.mjs'

function scan(name, text = '', dir = 'assets') {
  const root = mkdtempSync(join(tmpdir(), 'sola-site-'))
  try {
    mkdirSync(join(root, dir), { recursive: true })
    writeFileSync(join(root, dir, name), text)
    return publicFiles(root)
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
}

test('both builds reject local notes as raw files or rendered pages', () => {
  for (const name of ['maintenance.local.md', 'maintenance.local.html'])
    assert.throws(() => scan(name), /Unexpected local maintenance notes/)
})

test('keep comparison pages out of both builds without blocking scene thumbnails', () => {
  for (const dir of ['marks', 'scenes', 'scenes/blender'])
    assert.throws(() => scan('index.html', '', dir), /Unexpected gallery page/)
  assert.ok(scan('dusk-rail.webp', '', 'scenes').has('/scenes/dusk-rail.webp'))
})

test('both builds reject authoring files, models and standalone source maps', () => {
  for (const name of [
    'air.blend1',
    'air.py',
    'ship.GLB',
    'ship.gltf',
    'cape.obj',
    'scene.fbx',
    'app.js.map',
    'bundle.css.map.gz'
  ])
    assert.throws(
      () => scan(name),
      (error) => error.message.endsWith('/assets/' + name)
    )
})

test('bundled models and source map directives fail the build', () => {
  const map = 'sourceMappingURL=data:application/json;base64,e30='
  for (const [file, text] of [
    ['app.js', 'load();\n//# ' + map],
    ['style.css', 'a{}/*# ' + map + ' */'],
    ['study.html', '<script>//# ' + map + '</script>'],
    ['bundle.mjs', '//# sourceMappingURL=app.js.map']
  ])
    assert.throws(() => scan(file, text), /source map directive/)
  assert.throws(
    () => scan('scene.js', 'const mesh="data:model/gltf-binary;base64,AAAA"'),
    /Embedded 3D model/
  )
})

test('images, shader comments, documentation and unrelated assets remain publishable', () => {
  for (const [name, text] of [
    ['air.webp', ''],
    ['trail.js', 'const glsl = "// coordinates from camera.py"'],
    ['notes.html', '<code>//# sourceMappingURL=main.js.map</code>'],
    ['search.js', 'const example = "//# sourceMappingURL=main.js.map"'],
    ['demo.webm', '']
  ])
    assert.deepEqual(scan(name, text), new Set(['/assets/' + name]))
})
