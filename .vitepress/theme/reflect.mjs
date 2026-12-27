// Every run starts with the same writable data property and a fresh receiver.
export function inspectAssignment(mode, value = 'A') {
  if (!['proxy', 'target', 'other'].includes(mode)) throw new TypeError('Unknown receiver')
  const events = []
  const target = { a: 'a' }
  const other = {}
  const proxy = new Proxy(target, {
    set(obj, key, next, receiver) {
      events.push('set')
      const destination = mode === 'proxy' ? receiver : mode === 'target' ? obj : other
      return Reflect.set(obj, key, next, destination)
    },
    defineProperty(obj, key, descriptor) {
      events.push('defineProperty')
      return Reflect.defineProperty(obj, key, descriptor)
    }
  })
  proxy.a = value
  return {
    events,
    value,
    destination: Object.hasOwn(other, 'a') ? 'other' : 'target',
    target: target.a,
    other: other.a,
    proxy: proxy.a
  }
}

export function traceAssignment(useReceiver) {
  const { events, target } = inspectAssignment(useReceiver ? 'proxy' : 'target')
  return { events, value: target }
}
