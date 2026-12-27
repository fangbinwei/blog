import { test } from 'node:test'
import assert from 'node:assert/strict'
import { moveZeroes } from '../.vitepress/theme/trace.mjs'
import { listPosts } from '../.vitepress/posts.mjs'
import { publicNotes } from '../scripts/notes.mjs'
import { searchSections } from '../.vitepress/searchSections.mjs'

test('search reaches individual headings after interactive Vue blocks', () => {
  const rows = searchSections(
    '<p>引子</p><PropellerStudy /><h2 id="云">远云<a class="header-anchor">#</a></h2>' +
      '<p>视差</p><AnotherDemo /><h3 id="turn">四分之一圈</h3><p>木纹</p>',
    '/notes/airship.html',
    { title: '飞艇' }
  )
  assert.deepEqual(
    rows.map(({ url, heading, text }) => [url, heading, text]),
    [
      ['/notes/airship.html', undefined, '引子'],
      ['/notes/airship.html#云', '远云', '视差'],
      ['/notes/airship.html#turn', '四分之一圈', '木纹']
    ]
  )
})

test('all zero placements up to length eight preserve order and never overwrite unread values', () => {
  for (let length = 0; length <= 8; length++) {
    for (let mask = 0; mask < 2 ** length; mask++) {
      const input = Array.from({ length }, (_, i) => ((mask >> i) & 1 ? i + 1 : 0))
      const frames = moveZeroes(input)
      for (const { values, c, j } of frames) {
        assert.ok(j <= c)
        assert.deepEqual(values.slice(c), input.slice(c))
      }
      assert.deepEqual(frames.at(-1).values, [...input.filter(Boolean), ...input.filter((n) => !n)])
    }
  }
  assert.deepEqual(moveZeroes([0, 1, 0, 3, 12])[2].values, [1, 1, 0, 3, 12])
})
test('archive ignores placeholders and rejects missing publication dates', () => {
  const page = { url: '/note.html', frontmatter: { category: 'Vue', title: 'x', description: 'y' } }
  assert.throws(() => listPosts([page]))
  assert.deepEqual(
    listPosts([{ frontmatter: { archived: true } }, { frontmatter: { layout: 'home' } }]),
    []
  )
})
test('Inkpress accepts public metadata only within the selected site', () => {
  const source = {
    path: '指南/入门.html',
    title: '开始',
    headings: [{ text: '安装' }],
    report: 'hidden',
    outlinks: ['secret']
  }
  const notes = (path) =>
    publicNotes({ pages: [{ ...source, path }], navTree: {} }, 'https://notes.example.org/public/')
  assert.deepEqual(notes(source.path), [
    {
      title: '开始',
      url: new URL('https://notes.example.org/public/' + source.path).href,
      text: '安装'
    }
  ])
  for (const bad of [
    '../private.html',
    '//other.example.org/x.html',
    'javascript:alert(1)',
    'x.html?token=abc'
  ])
    assert.throws(() => notes(bad))
})

import { traceAssignment } from '../.vitepress/theme/reflect.mjs'
test('receiver changes the trap sequence, preserving the assignment', () => {
  assert.deepEqual(traceAssignment(true), { events: ['set', 'defineProperty'], value: 'A' })
  assert.deepEqual(traceAssignment(false), { events: ['set'], value: 'A' })
})
