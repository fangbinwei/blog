---
title: "让太阳落下，让月亮升起"
description: "把《海角灯塔》停在第 1.2 秒。太阳已经落下，月亮还没升起，海面上剩下一点暖色。"
category: "制作手记"
date: "2026-12-27"
scene: headland
interactive: true
---

<script setup>
import { ref } from 'vue'
import SunsetStudy from '../../.vitepress/theme/SunsetStudy.vue'
const study = ref()
</script>

# 让太阳落下，让月亮升起

首页切换昼夜要用 2.4 秒。我最喜欢的是正中间那一帧。天还亮着，灯塔旁的几扇窗也亮了，海面上方却空了一小会儿。

把滑块拖到「余晖」，再点一下「仅叠化」。留意海天相接的地方。

<SunsetStudy ref="study" />

## 两张图之间的颜色

白天和夜晚，Blender 的相机都架在同一个位置。屋檐、塔尖、礁石一一对齐。把日景慢慢淡出去，夜景就能从原处显出来。

可到了第 1.2 秒，两张图各占一半，海平线上的光也跟着暗了下去。黄昏里那一抹橙色，在两张底图里都找不到。

我给这段过渡单独加了一层暖光。把进度记作 `t`，从 0 走到 1。暖光的强度跟着 `sin(π × t)` 变化，在中点最亮，两端恰好归零。离海平线越远，这层光就越淡。

## 半轮太阳

把画面停在<button class="sun-cue" type="button" @click="study.jump('日落')">日落</button>。第 0.76 秒，太阳刚好有一半沉进海里。再看<button class="sun-cue" type="button" @click="study.jump('月升')">月升</button>。第 1.64 秒，同一片海面上露出了半轮冷白的月亮。

两张底图都留着一片空天。圆盘由 WebGL 单独绘制，海平线在画面从上往下的 59.4% 处。圆盘经过这里，线以下的部分被遮住，交界处留一点柔边。

太阳还会往下走一段。等它的上沿也沉下去，才轮到月亮沿着原路升起。两者交接的那一帧，圆心已经在海平线以下，连边缘都看不见。

## 再按一次

回到<button class="sun-cue" type="button" @click="study.jump('白天')">白天</button>，按下「播放」。趁天还没黑，点一下「反向」。

首页的日月按钮也能这样操作。从白天开始，第一次按下，终点是夜晚。假如进度刚走到三分之一就又按了一次，终点改回白天，进度从三分之一往回走。光、海平线上的圆盘和窗里的灯，都跟着同一个数值变化。

于是，只要停得够早，就能看见太阳刚碰到海面，又慢慢升了起来。

<a href="/?scene=headland" target="_self">回到《海角灯塔》试试日月按钮 →</a>

<style scoped>
.sun-cue {
  color: var(--vp-c-brand-1);
  text-decoration: underline;
  text-underline-offset: 0.25em;
  padding-inline: 0.18em;
  font: inherit;
}
</style>
