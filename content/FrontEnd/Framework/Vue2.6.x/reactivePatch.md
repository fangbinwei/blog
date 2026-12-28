---
title: "改一个 class，Vue 2 做了什么？"
description: "把响应式数据、渲染 Watcher 和 DOM 更新串起来。"
category: "Vue"
interactive: true
date: "2020-07-21"
---

<script setup>
import CodeStudy from '../../../../.vitepress/theme/CodeStudy.vue'
</script>

# 改一个 class，Vue 2 做了什么？ {#patch与响应式}

> Vue 2.6.11

<CodeStudy kind="vue">两次赋值，DOM 更新几次？</CodeStudy>

在这个 Vue 2 示例里，同一轮同步代码连续修改两次 `class`，数据会立即改变，DOM 要等队列里的渲染 Watcher 执行后才更新。试试「改回原值」，这次组件重新渲染了，DOM 却一次也没写。

Vue一大特点就是在响应式数据变化的时候, 页面的 DOM 会自动随之更新.

**src/core/instance/lifecycle.js**
```js
updateComponent = () => {
  vm._update(vm._render(), hydrating)
}
new Watcher(vm, updateComponent, noop, {
  before () {
    if (vm._isMounted && !vm._isDestroyed) {
      callHook(vm, 'beforeUpdate')
    }
  }
}, true /* isRenderWatcher */)
```

`new Watcher(...)`的执行, 使得当响应式数据(在template中使用到的)变化的时候, 会触发重新执行`updateComponent`, 从而触发patch的过程.

在patch章节有提到, patch有两个应用场景. vnode创建时(根据vnode挂载DOM), 和vnode更新时(根据新旧vnode更新DOM).

## 单组件场景
一个组件维护着一个template, 如果这个template里没有包含别的组件, 那么这个就是一个单组件场景, 足够简单.

比如下面的根组件, 其没有props, 所以其patch不受外部控制; 其template中没有嵌套的组件, 所以其本身也不触发别的组件的更新.

```js
new Vue({
  el: '#app',
  data() {
    return {
      cls: 'test'
    }
  },
  render(h) {
    return h(
      'div',
      {
        class: this.cls
      },
      ['child1']
    )
  }
})
```

当`cls`变化的时候, 会执行`updateComponent`, render出最新的vnode tree, 然后对比新旧vnode tree, 执行patch过程来更新DOM.

这里思考一下, class更新的时候, Vue最终要在DOM中去更改元素的class attribute. 除了class, 与DOM操作相关的还有style, attrs, domProps, on等

每当更新DOM的时候, Vue需要根据新旧vnode去更新DOM, 所以Vue把这一类操作的代码统一抽象出来, 放置在`src/platforms/web/runtime/modules/`

```bash
platforms/web/runtime/modules
├── attrs.js
├── class.js
├── dom-props.js
├── events.js
├── index.js
├── style.js
└── transition.js
```

```js

updateComponent = () => {
  vm._update(vm._render(), hydrating)
}

Vue.prototype._update = function (vnode: VNode, hydrating?: boolean) {
  const vm: Component = this
  const prevEl = vm.$el
  const prevVnode = vm._vnode
  // ...
  vm._vnode = vnode
  if (!prevVnode) {
    vm.$el = vm.__patch__(vm.$el, vnode, hydrating, false /* removeOnly */)
  } else {
    // updates
    vm.$el = vm.__patch__(prevVnode, vnode)
  }
  // ...
}
```


## 嵌套组件场景

把上面的 div 抽成一个子组件。如果只改父组件的 `cls`，谁来更新这个 div？

```js
const Child = {
  props: ['cls'],
  render(h) {
    return h('div', { class: this.cls }, ['child1'])
  }
}

// 替换上面根组件里的 render
function render(h) {
  return h(Child, { props: { cls: this.cls } })
}
```

这里有两次读取 `this.cls`。父组件读自己的 data，把值传下去。子组件读自己的 prop，用它来决定 div 的 class。两次读取分别发生在各自的渲染 Watcher 里。

父组件的 `cls` 从 `test` 改成 `active`，父组件先重新渲染。对比新旧 vnode 时，Vue 发现还是同一个 `Child`，沿用原来的实例，通过 [prepatch](https://github.com/vuejs/vue/blob/v2.6.11/src/core/vdom/create-component.js#L51-L64) 把新的 prop 传给它。

这时子组件的 `cls` 才发生变化，子组件的渲染 Watcher 也跟着入队。最后，真正把 `active` 写到 div 上的，是子组件这次 patch 里的 class 模块。
