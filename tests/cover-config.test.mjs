import { test } from 'node:test'
import assert from 'node:assert/strict'
import { listPosts } from '../.vitepress/posts.mjs'

const path = '/FrontEnd/Vue/Example.html'
function cover(extra = {}, url = path) {
  const frontmatter = {
    category: 'Vue',
    title: '笔记',
    date: '2026-12-28',
    description: '摘要',
    ...extra
  }
  return listPosts([{ frontmatter, url }])[0].cover
}

test('category selects the default cover and the exact URL fixes its composition', () => {
  for (const [category, theme] of [
    ['Vue', 'lake'],
    ['JavaScript', 'reflection'],
    ['算法', 'stars'],
    ['工程化', 'bridge'],
    ['webpack', 'bridge'],
    ['Node.js', 'bridge'],
    ['AI', 'air'],
    ['随笔', 'cabin'],
    ['其他', 'cabin']
  ])
    assert.deepEqual(cover({ category }), { theme, seed: path })

  assert.deepEqual(cover({ title: '改过标题' }), cover())
  assert.deepEqual(cover({ cover: { seed: path } }, '/moved.html'), cover())
})

test('scene takes precedence over category and only explicit requests keep original art', () => {
  for (const scene of ['air', 'headland']) {
    assert.deepEqual(cover({ scene }), { theme: scene, seed: path })
    assert.deepEqual(cover({ scene, cover: 'original' }), {
      theme: scene,
      seed: path,
      original: true
    })
    assert.deepEqual(cover({ scene, cover: { seed: 0 } }), { theme: scene, seed: '0' })
  }
  assert.equal(cover({ scene: 'summit' }).theme, 'ridges')
  assert.equal(cover({ scene: 'rail' }).theme, 'bridge')
  assert.deepEqual(cover({ scene: 'air', cover: { theme: 'stars' } }), {
    theme: 'stars',
    seed: path
  })
  assert.deepEqual(cover({ cover: { theme: 'lake', seed: 1024 } }), { theme: 'lake', seed: '1024' })
})

test('invalid cover settings identify the field and article', () => {
  assert.throws(() => cover({ scene: 'rail', cover: 'original' }), /Original cover.*Example\.html/)
  for (const theme of ['unknown', 'constructor', '', null])
    assert.throws(() => cover({ cover: { theme } }), /cover\.theme.*Example\.html/)
  for (const seed of ['', '  ', false, null, [], {}, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1])
    assert.throws(() => cover({ cover: { seed } }), /cover\.seed.*Example\.html/)
  for (const value of ['lake', [], false, null])
    assert.throws(() => cover({ cover: value }), /cover object.*Example\.html/)
  assert.deepEqual(listPosts([{ frontmatter: { archived: true, cover: false } }]), [])
})
