import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createRetriever, fragments } from '../.vitepress/theme/retrieve.mjs'
import { searchSections } from '../.vitepress/searchSections.mjs'

const entries = [
  { url: '/one', title: '四分之一圈的光影', text: '光影变化。' },
  { url: '/two', title: '飞行', text: '只渲染四分之一圈。' },
  { url: '/two#orbit', title: '飞行', heading: '四分之一圈', text: '螺旋桨第二次转动。' },
  { url: '/js', title: 'Reflect.set', text: '代理的 receiver 决定写入哪个对象。' },
  { url: '/code', title: 'Vue', text: '组件的 class 更新由队列调度。' }
]
const search = createRetriever(entries)
test('empty query shows articles only; exact titles precede exact sections and mentions', () => {
  assert.equal(
    search('  ').some((r) => r.heading),
    false
  )
  assert.deepEqual(
    search('四分之一圈').map((r) => r.url),
    ['/one', '/two#orbit', '/two']
  )
})
test('identifiers survive normalization, and unknown required identifiers do not match', () => {
  assert.equal(search('Ｒｅｆｌｅｃｔ.set 中的 receiver')[0]?.url, '/js')
  assert.equal(search('Vue 的 CLASS 怎么更新？')[0]?.url, '/code')
  assert.equal(search('桨叶')[0]?.url, '/two#orbit')
  assert.deepEqual(search('Vue missingAPI 怎么更新？'), [])
  assert.deepEqual(search('哪里能买到青草？'), [])
})
test('a demo question brings its adjacent explanation along, without crossing headings', () => {
  const rows = searchSections(
    '<CodeStudy>两次赋值？</CodeStudy><p>数据立即改变，DOM 要等渲染队列执行后才更新。</p><h2 id="next">图例</h2><p>其他内容</p>',
    '/demo',
    { title: '例子' }
  )
  const [result] = createRetriever(rows)('两次赋值')
  assert.equal(result.preview, '两次赋值？\n数据立即改变，DOM 要等渲染队列执行后才更新。')
  assert.equal(result.url, '/demo')
})
test('highlights preserve source text including markup-like input and overlapping hits', () => {
  const original = '<i>Vue</i>响应式 🌙'
  const parts = fragments(original, ['vue', '响应', '应式', ''])
  assert.equal(parts.map((p) => p.text).join(''), original)
  assert.deepEqual(
    parts.filter((p) => p.hit).map((p) => p.text),
    ['Vue', '响应式']
  )
})
