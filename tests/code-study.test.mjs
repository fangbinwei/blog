import assert from 'node:assert/strict'
import { test } from 'node:test'
import { classCases, classSteps, hookCases, hookSteps } from '../.vitepress/theme/codeStudy.mjs'

test('a render watcher coalesces changes while data and DOM diverge', () => {
  const frames = classSteps(classCases[0].writes)
  assert.deepEqual(
    frames.map((frame) => frame.values),
    [
      ['test', '空闲', 'test', 'test'],
      ['dusk', '已入队', 'test', 'test'],
      ['night', '已入队', 'test', 'test'],
      ['night', '执行中', 'night', 'test'],
      ['night', '空闲', 'night', 'night']
    ]
  )
})

test('restoring the old class still renders once, writing the same value never queues', () => {
  const restored = classSteps(classCases[1].writes)
  const repeated = classSteps(classCases[2].writes)
  assert.equal(restored.filter(({ values }) => values[1] === '执行中').length, 1)
  assert.ok(restored.every(({ values }) => values[3] === 'test'))
  assert.ok(repeated.every(({ values }) => values[1] === '空闲'))
  assert.deepEqual(restored.at(-1).values, repeated.at(-1).values)
})

test('Tapable 0.2.8 forwards values only in waterfall mode, and zero bails', () => {
  const [plain, waterfall, bail] = hookCases.map(({ method }) => hookSteps(method))
  assert.deepEqual(plain.at(-1).values, ['2 → 0', '2 → 3', '2 → 6', 'undefined'])
  assert.deepEqual(waterfall.at(-1).values, ['2 → 0', '0 → 1', '1 → 3', '3'])
  assert.deepEqual(bail.at(-1).values, ['2 → 0', '跳过', '跳过', '0'])
  assert.equal(bail.length, 2)
  assert.deepEqual(waterfall[1].values, ['2 → 0', '待调用', '待调用', '—'])
})
