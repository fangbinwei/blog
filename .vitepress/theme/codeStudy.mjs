// One mounted element with a single render watcher. Each write runs in the
// same synchronous call stack. The queue and render pass below are a model.
export const classCases = [
  { label: '连续修改', writes: ['dusk', 'night'] },
  { label: '改回原值', writes: ['dusk', 'test'] },
  { label: '重复原值', writes: ['test', 'test'] }
]

export function classSteps(writes) {
  let cls = 'test'
  let queued = false
  const frames = []
  function capture(label, note, active, vnode = 'test', dom = 'test', running = false) {
    frames.push({
      label,
      note,
      active,
      values: [cls, running ? '执行中' : queued ? '已入队' : '空闲', vnode, dom]
    })
  }
  capture('初次渲染后', '模板已读取 cls，渲染 Watcher 正在监听它的变化。', [])
  for (const value of writes) {
    const changed = cls !== value
    const pending = queued
    cls = value
    queued ||= changed
    const note = !changed
      ? '写入的值和当前值相同，setter 直接返回。'
      : pending
        ? '数据已更新。同一个渲染 Watcher 已在队列里，只保留一份。'
        : '数据立刻改变，渲染 Watcher 进入队列。此时 DOM 还是原样。'
    capture(`cls = '${value}'`, note, changed ? [0, 1] : [0])
  }
  if (!queued) {
    capture('没有待执行的更新', '两次赋值都没有触发通知。重新渲染 0 次，class 写入 0 次。', [1])
    return frames
  }
  queued = false
  capture(
    '重新渲染',
    '队列中的 Watcher 开始执行。render 只读到最后一次写入的值。',
    [1, 2],
    cls,
    'test',
    true
  )
  // At this point patch compares the new class with the last one on the element.
  const note =
    cls === 'test'
      ? '重新渲染 1 次。新旧 class 相同，跳过写入，DOM 保持原样。'
      : '重新渲染 1 次。新旧 class 不同，DOM 只写入 1 次。'
  capture('patch', note, [2, 3], cls, cls)
  return frames
}

export const hookCases = [
  { label: '普通调用', method: 'applyPlugins' },
  { label: 'Waterfall', method: 'applyPluginsWaterfall' },
  { label: 'BailResult', method: 'applyPluginsBailResult' }
]

// A single numeric argument, three synchronous callbacks, no side effects.
// Each method follows the corresponding loop in Tapable 0.2.8.
export const callbacks = [
  { name: 'A', op: '−2', run: (x) => x - 2 },
  { name: 'B', op: '+1', run: (x) => x + 1 },
  { name: 'C', op: '×3', run: (x) => x * 3 }
]

export function hookSteps(method, initial = 2) {
  const waterfall = method === 'applyPluginsWaterfall'
  const bail = method === 'applyPluginsBailResult'
  const values = callbacks.map(() => '待调用')
  const snapshot = (label, note, active, output = '—') => ({
    label,
    note,
    active,
    values: [...values, output]
  })
  const steps = [
    snapshot('注册完成', `A、B、C 依次注册到同一个钩子。第一个回调收到 ${initial}。`, [])
  ]
  let current = initial
  for (const [i, callback] of callbacks.entries()) {
    const result = callback.run(current)
    values[i] = `${current} → ${result}`
    if (bail && result !== undefined) {
      values.fill('跳过', i + 1)
      steps.push(
        snapshot(
          `回调 ${callback.name} 返回 ${result}`,
          `只有 undefined 才会继续。返回 ${result} 时立即停止，后续回调不执行。`,
          [i, callbacks.length],
          String(result)
        )
      )
      return steps
    }
    const last = i === callbacks.length - 1
    if (waterfall) current = result
    const note = last
      ? waterfall
        ? `最后一个回调的返回值 ${result}，也就是整个调用的结果。`
        : '三个回调都执行了，返回值均被忽略。整个调用返回 undefined。'
      : waterfall
        ? `把这次的返回值 ${current} 传给下一个回调。`
        : `返回值被忽略，下一个回调仍收到 ${initial}。`
    steps.push(
      snapshot(
        `回调 ${callback.name} 返回 ${result}`,
        note,
        last ? [i, callbacks.length] : [i],
        last ? String(waterfall ? current : undefined) : '—'
      )
    )
  }
  return steps
}
