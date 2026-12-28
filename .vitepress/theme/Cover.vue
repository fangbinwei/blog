<script setup>
import { useId, computed } from 'vue'

const props = defineProps({ category: String, url: String, scene: String })
const id = useId()
const motif = computed(() => {
  if (props.scene === 'air') return 'air'
  if (props.scene === 'headland') return 'headland'
  if (props.category === '算法') return 'stars'
  if (props.category === 'JavaScript') return 'reflection'
  if (props.url.endsWith('/mixin-extend.html')) return 'ridges'
  if (props.url.endsWith('/reactivePatch.html')) return 'bridge'
  return 'cabin'
})
</script>

<template>
  <svg
    viewBox="0 0 180 120"
    preserveAspectRatio="xMidYMid slice"
    class="cover"
    :class="motif"
    aria-hidden="true"
  >
    <defs>
      <linearGradient :id="id" x2="0" y2="1">
        <stop stop-color="var(--zenith)" />
        <stop offset=".69" stop-color="var(--mist)" />
        <stop offset="1" stop-color="var(--zenith)" />
      </linearGradient>
      <path :id="id + '-pine'" d="M0-30l-6 14 3-1-5 9 4-1-6 10h9v3h2V1h9L4-9l4 1-5-9 3 1Z" />
    </defs>
    <rect width="180" height="120" :fill="'url(#' + id + ')'" />
    <g fill="var(--glow)">
      <circle
        v-for="([x, y], i) in [
          [26, 21],
          [62, 33],
          [130, 15],
          [152, 44],
          [90, 16],
          [115, 28],
          [41, 49]
        ]"
        :key="i"
        :cx="x"
        :cy="y"
        :r="i % 2 === 0 ? 1 : 0.65"
      />
    </g>
    <g v-if="motif === 'air'">
      <circle cx="31" cy="40" r="12" fill="var(--glow)" />
      <path
        d="M0 87q9-13 22-9 8-15 30-9 9 4 11 14 2-9 21-5t14 17H0Z"
        fill="var(--glow)"
        opacity=".35"
      />
      <path
        d="M0 103q16-19 35-11 13-4 21 9 18-5 29 1 6-18 26-9 7-15 20-9 10-21 28-14 10-8 21-9v61H0Z"
        opacity=".28"
      />
      <path
        d="M0 109q16-11 30-5 9-11 32-1 6 4 7 8 7-5 21 0 4-8 16-4 10-13 21-6 7-15 25-8 6-11 28-9v36H0Z"
        opacity=".55"
      />
      <g transform="rotate(-6 95 61)">
        <path d="M136 42q11-18 24-9l-8 8 7 3-9 3 5 9q-17-1-19-14Z" fill="#813b33" />
        <path
          d="M58 43l17 39m-4-28 8 28m44-24-5 22m21-39-17 37M88 55l4 31M108 59l-2 22"
          fill="none"
          stroke="currentColor"
          stroke-width="1"
        />
        <ellipse cx="99" cy="42" rx="46" ry="23" fill="#c3603b" />
        <path
          d="M70 24q-10 16 0 36Q53 42 70 24m10-3q22-5 44 2 13 15 1 38-19 7-45 2-12-21 0-42Z"
          fill="var(--glow)"
          opacity=".86"
        />
        <path
          d="M53 42q44-14 92 0-46 13-92 0m43-23q-7 21 0 46m12-46q10 23 0 46m27-37q7 11 0 28"
          fill="none"
          stroke="currentColor"
          stroke-width="1"
          opacity=".49"
        />
        <path d="M63 73q25 10 60 4-5 15-25 15-21 1-35-19m23 5v-8h26l5 8" />
        <path d="M88 73h24" stroke="var(--glow)" stroke-dasharray="4 2" stroke-width="3" />
        <path
          d="M118 81h10m-3-7 5 14"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
        />
      </g>
    </g>
    <g v-else-if="motif === 'headland'">
      <circle cx="53" cy="66" r="15" fill="var(--glow)" />
      <path
        d="M0 68Q18 65 26 70L34 75H0ZM180 49L161 55L154 62L148 60L126 70L89 76H180Z"
        opacity=".34"
      />
      <path d="M0 74H180V120H0Z" opacity=".57" />
      <g fill="var(--glow)">
        <path
          d="M36 76h29l-20 2Zm9 5 17-1-9 2Zm-1 5 16-1-11 2Zm9 5 16-1-14 2Zm-19 6 26-2-9 2Zm6 5 27-2-19 3Z"
        />
        <path d="M29 27l88 9v3L17 47Z" opacity=".24" />
      </g>
      <path d="M180 77L163 73 141 78 120 73 102 79 98 88 87 91 82 103 60 109 54 120H180Z" />
      <path d="M105 78l6-36h12l4 33Z" fill="#e7d6b6" />
      <path d="M117 42l6 1 4 32-9 1Z" fill="#9b765e" />
      <path d="M108 33l9-7 10 7-2 1v7h3v2l-4 3h-14l-4-3v-2h3v-7Z" />
      <path d="M112 34h10v6h-10Zm0 17h3v5h-3Zm0 10h3v5h-3Z" fill="var(--glow)" />
      <path d="M128 76v-9l11-8 11 8v10Z" fill="#dba47b" />
      <path d="M125 68l14-11 14 11-4 1-10-8-11 9Z" fill="#8b3c2e" />
      <path d="M133 69h4v5h-4Zm8 0h4v5h-4Z" fill="var(--glow)" />
      <path
        d="M128 76q24 2 14 8t-19 17q-6 6 22 19h-18q-16-11-7-20t21-17q5-5-13-7Z"
        fill="var(--mist)"
        opacity=".57"
      />
    </g>
    <g v-else-if="motif === 'stars'">
      <path
        d="M32 49L61 25 86 43 119 36 144 56 86 43 67 61 32 49"
        fill="none"
        stroke="var(--glow)"
        stroke-width="1.3"
      />
      <g fill="var(--glow)">
        <circle
          v-for="([x, y], i) in [
            [32, 49],
            [61, 25],
            [86, 43],
            [119, 36],
            [144, 56],
            [67, 61]
          ]"
          :key="i"
          :cx="x"
          :cy="y"
          :r="i === 2 ? 4 : 2.6"
        />
      </g>
      <path d="M0 52l21 15 5-3 8 8 15-5 20 16 41-22 24 9 25-16 21 1v65H0Z" opacity=".35" />
      <path d="M0 63l13 9 3-1 4 4 7-2 15 11 24 4 48-14 24 8 42-15v53H0Z" opacity=".6" />
      <path d="M0 82l32 5 25 9 19-3 38 9 41-18 25-4v40H0Z" />
      <use
        v-for="(x, i) of [5, 14, 21, 31, 40, 45, 58, 137, 145, 155, 161, 174]"
        :key="x"
        :href="'#' + id + '-pine'"
        :transform="
          'translate(' +
          x +
          ' ' +
          (i < 4 || i > 9 ? 89 : 97) +
          ') scale(' +
          (0.32 + ((i * 7) % 5) * 0.12) +
          ')'
        "
      />
    </g>
    <g v-else-if="motif === 'reflection'">
      <circle cx="106" cy="47" r="15" fill="var(--glow)" />
      <path d="M0 47L25 37 41 45 55 44 97 63 124 64 160 47 180 44V70H0Z" opacity=".31" />
      <path d="M0 49q10-3 32 7t43 11l12 4H0ZM180 54l-50 14-21 3h71Z" opacity=".76" />
      <path
        d="M86 74h36m-24 4h31m-48 4h28m-12 4h21m-19 4h36m-60 4h35m-7 4h18"
        fill="none"
        stroke="var(--glow)"
        stroke-width="2"
      />
      <path d="M43 84h34l-8 5H48Zm17-1V54l-14 27Zm3-21v21l11-2Z" />
      <path d="M0 98l14 1 38 7 30 3 21 11H0ZM180 92l-24 4-13 7-21 2-48 15h106Z" />
    </g>
    <g v-else-if="motif === 'ridges'">
      <circle cx="124" cy="35" r="14" fill="var(--glow)" />
      <path d="M0 60l29-18 24 20 43-34 24 30 26-9 34 21v50H0Z" opacity=".37" />
      <path d="M0 64l48-31 49 49 40-21 43 11v48H0Z" opacity=".54" />
      <path
        d="M48 33L27 56l16-8 3 6 6-9 19 11ZM96 28L78 49l14-6 6 5 2-9 11 8Z"
        fill="var(--glow)"
        opacity=".91"
      />
      <path d="M0 74Q44 52 89 84L153 55 180 50V120H0Z" opacity=".72" />
      <path d="M0 76l46 4 64 27 47-15 23-15v43H0Z" />
      <path
        d="M113 75q-31 7-1 14t-4 16q-24 5-9 15H76q-7-11 25-16 37-7 6-15t6-14"
        fill="var(--mist)"
      />
      <use
        v-for="(x, i) in [3, 17, 28, 42, 51, 151, 169, 180]"
        :key="x"
        :href="'#' + id + '-pine'"
        :transform="
          'translate(' + x + ' ' + (i < 5 ? 84 : 98) + ') scale(' + (i % 2 ? 0.87 : 0.5) + ')'
        "
      />
    </g>
    <g v-else-if="motif === 'bridge'">
      <circle cx="63" cy="39" r="16" fill="var(--glow)" />
      <path d="M0 42Q40 47 90 73Q142 46 180 42V120H0Z" opacity=".28" />
      <path d="M0 68l31-13 51 30 57-12 41-18v65H0Z" opacity=".44" />
      <g transform="rotate(-4 90 60)">
        <path
          d="M0 61H180V120H0Z M19 120V87a20 18 0 0 1 40 0v33m9 0V87a20 18 0 0 1 40 0v33m9 0V87a20 18 0 0 1 40 0v33"
          fill-rule="evenodd"
        />
        <path stroke="currentColor" d="M0 58h180" />
        <path d="M81 58V48q0-3 3-3h43l8 8v5Z" fill="#b35233" />
        <path d="M85 51h42" stroke="var(--glow)" stroke-dasharray="4 2" stroke-width="4" />
      </g>
      <path d="M0 58l42 27 10 22 26 13H0ZM180 53l-33 23-14 26-29 18h76Z" />
    </g>
    <g v-else>
      <circle cx="112" cy="33" r="12" fill="var(--glow)" />
      <path d="M0 74l27-21 22 6 19-12 27 18 49-22 36 8v69H0Z" opacity=".33" />
      <path d="M0 65q62 42 180-8v63H0Z" opacity=".5" />
      <path d="M0 84q45-8 90 5t90-9v40H0Z" />
      <g transform="translate(70 65)">
        <path d="M0 26V8L18-5h28L62 9v20Z" fill="#965535" />
        <path d="M18-9h30L64 9H33L17-4 0 10l-4-2Z" />
        <path d="M10 10h9v8h-9Zm28 4h7v8h-7Zm10 0h7v8h-7Z" fill="var(--glow)" />
      </g>
      <use
        v-for="(x, i) in [6, 18, 32, 46, 56, 142, 151, 170, 182]"
        :key="x"
        :href="'#' + id + '-pine'"
        :transform="'translate(' + x + ' 92) scale(' + (i % 2 ? 1.53 : 0.84) + ')'"
      />
      <path d="M92 90q10 2-6 10t8 20H66q-12-12 13-20 15-6 13-10" fill="var(--mist)" opacity=".6" />
    </g>
  </svg>
</template>

<style scoped>
.cover {
  --tone: #739fbd;
  --zenith: color-mix(in srgb, var(--tone) 73%, var(--shore));
  --mist: color-mix(in srgb, var(--shore) 42%, #ffebc9);
  --glow: #fff9db;
  color: color-mix(in srgb, var(--tone) 40%, #112c41);
  fill: currentColor;
}
.stars {
  --tone: #5074a2;
}
.air {
  --tone: #b98260;
  --zenith: #80b9c8;
  --mist: #ffdaab;
}
.headland {
  --tone: #4b829b;
  --zenith: #8996bf;
  --mist: #ffa773;
}
.reflection {
  --tone: #e89964;
}
.ridges {
  --tone: #6cafa5;
}
.bridge {
  --tone: #a18ba3;
}
.cabin {
  --tone: #6699a5;
}
:root[data-sky='dusk'] .cover {
  --zenith: color-mix(in srgb, var(--tone) 44%, #986d8d);
  --mist: color-mix(in srgb, var(--tone) 12%, #ffbd83);
  --glow: #ffe5a0;
  color: color-mix(in srgb, var(--tone) 25%, #38203d);
}
.dark .cover {
  --zenith: color-mix(in srgb, var(--tone) 19%, #091631);
  --mist: color-mix(in srgb, var(--tone) 66%, #193148);
  --glow: #ffdf9c;
  color: #101e33;
}
</style>
