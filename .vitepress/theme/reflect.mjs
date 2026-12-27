export function traceAssignment(useReceiver) {
  const events = []
  const target = { a: 'a' }
  const proxy = new Proxy(target, {
    set(obj, key, value, receiver) {
      events.push('set')
      return Reflect.set(obj, key, value, useReceiver ? receiver : obj)
    },
    defineProperty(obj, key, descriptor) {
      events.push('defineProperty')
      return Reflect.defineProperty(obj, key, descriptor)
    }
  })
  proxy.a = 'A'
  return { events, value: target.a }
}
