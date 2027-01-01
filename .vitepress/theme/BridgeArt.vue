<script setup>
import { useId, inject, ref, watchPostEffect } from 'vue'
const clipId = useId()
const { displayedPoster } = inject('sceneSchedule')
const screens = ref()
// An SVG <image> can fetch the whole panorama again. Copy its decoded pixels instead.
watchPostEffect(() => {
  const canvas = screens.value
  const image = displayedPoster.value
  if (canvas && image) canvas.getContext('2d')?.drawImage(image, 0, 0, canvas.width, canvas.height)
})
</script>
<template>
  <svg class="bridge" viewBox="0 0 320 125" aria-hidden="true">
    <defs>
      <clipPath :id="clipId">
        <rect x="20" y="32" width="110" height="70" rx="4" />
        <rect x="146" y="11" width="153" height="90" rx="4" />
      </clipPath>
    </defs>
    <g fill="#263754">
      <rect x="16" y="28" width="118" height="78" rx="7" />
      <path d="M8 105h134q0 6-8 6H16q-8 0-8-6" />
      <rect x="142" y="7" width="161" height="98" rx="7" />
      <path d="M212 102h21l2 12h15v3h-55v-3h15z" />
    </g>
    <g :clip-path="'url(#' + clipId + ')'">
      <foreignObject x="10" y="4" width="300" height="100">
        <canvas ref="screens" width="600" height="200" style="width: 100%; height: 100%" />
      </foreignObject>
    </g>
    <path
      d="M55 66H225"
      fill="none"
      stroke="var(--vp-c-brand-1)"
      stroke-width="2.5"
      stroke-dasharray="4 4"
    />
    <circle cx="55" cy="66" r="4" fill="#ffda7b" />
    <g transform="translate(224 66)">
      <path
        class="pointer"
        d="M0 0v21l5-5 5 9 4-2-5-9h8z"
        fill="white"
        stroke="#172442"
        stroke-linejoin="round"
        stroke-width="2"
      />
    </g>
  </svg>
</template>
<style scoped>
.bridge {
  width: 100%;
  margin-block: 12px;
}
@media (prefers-reduced-motion: no-preference) {
  .app-card:is(:hover, :focus-visible) .pointer {
    animation: cross 0.9s ease-out;
  }
  @keyframes cross {
    from {
      transform: translateX(-162px);
    }
    to {
      transform: translateX(0);
    }
  }
}
</style>
