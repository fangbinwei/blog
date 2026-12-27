import { test } from 'node:test'
import assert from 'node:assert/strict'
import { inspectAssignment } from '../.vitepress/theme/reflect.mjs'

test('proxy and target share a value but only the proxy intercepts definition', () => {
  for (const value of ['A', '', 'a', '月亮']) {
    const state = { value, destination: 'target', target: value, proxy: value, other: undefined }
    assert.deepEqual(inspectAssignment('proxy', value), {
      ...state,
      events: ['set', 'defineProperty']
    })
    assert.deepEqual(inspectAssignment('target', value), { ...state, events: ['set'] })
  }
})

test('another receiver gets its own property and each run starts fresh', () => {
  const value = 'proxy.a = "A"'
  assert.deepEqual(inspectAssignment('other', value), {
    events: ['set'],
    value,
    destination: 'other',
    target: 'a',
    proxy: 'a',
    other: value
  })
  assert.equal(inspectAssignment('proxy').other, undefined)
  assert.throws(() => inspectAssignment('unknown'), TypeError)
})
