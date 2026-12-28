<script setup>
import { computed, useId } from 'vue'
import { coverArt } from './coverArt.mjs'

const props = defineProps({ theme: String, seed: String, original: Boolean })
const id = useId()
const art = computed(() => (props.original ? null : coverArt(props)))
const subject = computed(() => art.value?.subject)
const sun = computed(() => art.value?.sun)
</script>

<template>
  <svg
    viewBox="0 0 180 120"
    preserveAspectRatio="xMidYMid slice"
    class="cover"
    :class="[theme, { original }]"
    :data-theme="theme"
    aria-hidden="true"
  >
    <defs>
      <linearGradient :id="id" x2="0" y2="1">
        <stop stop-color="var(--zenith)" />
        <stop offset=".69" stop-color="var(--mist)" />
        <stop offset="1" stop-color="var(--zenith)" />
      </linearGradient>
      <radialGradient v-if="!original" :id="id + '-halo'">
        <stop stop-color="var(--glow)" stop-opacity=".85" />
        <stop offset="1" stop-color="var(--glow)" stop-opacity="0" />
      </radialGradient>
      <linearGradient v-if="art?.water" :id="id + '-water'" x2="0" y2="1">
        <stop stop-color="var(--water)" />
        <stop offset="1" stop-color="var(--deep)" />
      </linearGradient>
    </defs>
    <rect width="180" height="120" :fill="'url(#' + id + ')'" />
    <g v-if="original" fill="var(--glow)">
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

    <g v-else>
      <template v-if="!art.constellation">
        <circle :cx="sun.x" :cy="sun.y" r="57" :fill="'url(#' + id + '-halo)'" class="halo" />
        <circle :cx="sun.x" :cy="sun.y" :r="sun.radius" fill="var(--glow)" />
      </template>
      <path
        :d="art.stars"
        stroke="var(--glow)"
        stroke-width="1.15"
        stroke-linecap="round"
        class="dust"
      />
      <path :d="art.far.d" fill="var(--far)" />
      <path v-if="art.far.caps && !art.water" :d="art.far.caps" fill="var(--snow)" />
      <g v-if="art.alps" :transform="art.alps.transform">
        <path :d="art.alps.d" fill="var(--far)" />
        <path :d="art.alps.shade" fill="var(--middle)" opacity=".58" />
        <path :d="art.alps.caps" fill="var(--sail)" />
      </g>
      <path :d="art.mid.d" fill="var(--middle)" />
      <template v-if="art.water">
        <path :d="'M0 ' + art.water.horizon + 'H180V120H0Z'" :fill="'url(#' + id + '-water)'" />
        <g stroke="var(--glow)" stroke-linecap="round">
          <path :d="art.water.waves" stroke-width=".6" opacity=".28" />
          <path :d="art.water.reflection" stroke-width="1.3" opacity=".83" />
        </g>
      </template>
    </g>

    <g v-if="theme === 'air'">
      <template v-if="original">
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
      </template>
      <g v-else>
        <path :d="art.clouds[0]" fill="var(--snow)" opacity=".65" />
        <path :d="art.pines" fill="var(--near)" />
        <path :d="art.clouds[1]" fill="var(--cloud)" opacity=".76" />
        <path :d="art.clouds[2]" fill="var(--middle)" />
        <path :d="art.clouds[3]" fill="var(--near)" />
      </g>
      <g
        :transform="
          original
            ? null
            : `translate(${subject.x} ${subject.y}) scale(${subject.facing * subject.scale} ${subject.scale}) translate(-100 -52)`
        "
      >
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
    </g>
    <g
      v-else-if="theme === 'headland'"
      :transform="!original && sun.x > 90 ? 'translate(180 0) scale(-1 1)' : null"
    >
      <template v-if="original">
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
      </template>
      <path v-else d="M29 27l88 9v3L17 47Z" fill="var(--glow)" opacity=".24" />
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

    <g v-else-if="art.constellation">
      <path :d="art.constellation.lines" fill="none" stroke="var(--glow)" stroke-width="1.3" />
      <circle
        v-for="([x, y], i) in art.constellation.points"
        :key="i"
        :cx="x"
        :cy="y"
        :r="i === 2 ? 3.7 : 2.5"
        fill="var(--glow)"
      />
      <path d="M0 79Q52 84 90 105T180 75V120H0Z" fill="var(--near)" />
      <path :d="art.pines" />
      <path d="M0 89Q62 93 86 113Q120 96 180 90V120H0Z" />
    </g>
    <g v-else-if="art.water">
      <g v-if="art.lake" fill="var(--near)">
        <path :d="art.lake.banks" />
        <path :d="art.lake.trees" />
      </g>
      <path v-else d="M0 57l29 9 8 6H0ZM180 54l-24 6-18 15H180Z" fill="var(--near)" />
      <g
        v-if="art.lake?.motif === 'lodge'"
        :transform="`translate(${subject.x} 84) scale(${-subject.facing} 1)`"
      >
        <path d="M-46 2l6-5 27-3 27 3 4 4v2h-64Z" />
        <path d="M-24 0v-15l6-8h18l9 9V0Z" fill="#ac5634" />
        <path d="M-29-14l9-11H0l13 12-4 1-10-9-6 8H-29Z" />
        <path d="M-20-10h4v5h-4Zm7 0h4v5h-4Zm11-2h5v6h-5Z" fill="var(--glow)" />
        <path
          d="M11-1H42V1H11ZM20 0h2v4h-2Zm17 0h2v4h-2ZM-35 0h-2v-8h-5l4-7h-3l5-15 6 15h-3l4 7h-6Z"
        />
        <path d="M-24 6H9m-32 3h19m-14 3h8" stroke="currentColor" opacity=".5" stroke-width="1.5" />
        <path d="M-18 5v5m17-5v3" stroke="var(--glow)" stroke-width="1.5" opacity=".8" />
      </g>
      <g
        v-else-if="art.lake?.motif === 'canoe'"
        :transform="`translate(${subject.x} ${subject.y})`"
      >
        <path d="M-24-4Q-1 1 24-5L16 4H-15Z" fill="#a44932" />
        <path
          d="M-23-4Q-1 1 24-5M-16 6h28m-23 3h11"
          fill="none"
          stroke="currentColor"
          stroke-width="1.6"
        />
        <circle cy="-12" r="3.1" />
        <path d="M-5-2q1-14 9-5l6-1v3L5-3Z" />
        <path d="M12-11L2 6" stroke="currentColor" stroke-width="1.7" />
      </g>
      <g v-else :transform="`translate(${subject.x} ${subject.y}) scale(${subject.scale})`">
        <path d="M-13 0H12L7 4H-8Z" />
        <path d="M0 -2V-24L-11 -2ZM2 -2V-19L9 -2Z" fill="var(--sail)" />
        <path d="M0 -25v24" stroke="currentColor" stroke-width=".8" />
        <path d="M0 -25l6 1.4-6 1Z" fill="#c2583a" />
        <path d="M-7 6h12m-11 2h7m-4 2h9" stroke="currentColor" stroke-width=".75" opacity=".54" />
        <circle cx="2" cy="-2" r="1" fill="var(--glow)" />
      </g>
      <g v-if="art.lake">
        <path :d="art.lake.near" />
        <path :d="art.lake.foregroundTrees" />
      </g>
      <path v-else d="M0 98l14 1 38 7 16 3 12 13H0ZM180 96l-24 2-13 7-21 3-24 14h82Z" />
    </g>
    <g v-else-if="theme === 'ridges'">
      <path d="M0 74Q44 52 89 84L153 55 180 50V120H0Z" fill="var(--near)" />
      <path d="M0 76l46 4 64 27 47-15 23-15v43H0Z" />
      <path
        d="M113 75q-31 7-1 14t-4 16q-24 5-9 15H76q-7-11 25-16 37-7 6-15t6-14"
        fill="var(--mist)"
      />
      <path :d="art.pines" />
    </g>
    <g v-else-if="theme === 'bridge'">
      <g :transform="`rotate(${subject.slope} 90 60)`">
        <g v-if="subject.truss">
          <path d="M-10 59H190V62H-10ZM-10 73H190V76H-10ZM47 75h11l2 65H45ZM122 75h11l2 65h-15Z" />
          <path
            :d="'M-6 74l' + '9 -13 9 13 '.repeat(11)"
            fill="none"
            stroke="currentColor"
            stroke-width="3"
          />
        </g>
        <path
          v-else
          d="M-10 60H190V140H-10Z M19 140V87a20 18 0 0 1 40 0v53m9 0V87a20 18 0 0 1 40 0v53m9 0V87a20 18 0 0 1 40 0v53"
          fill-rule="evenodd"
        />
        <path stroke="currentColor" d="M0 59h180" stroke-width="2.1" />
        <g
          :transform="`translate(${subject.x} 0) scale(${-subject.facing} 1) translate(${subject.double ? -84 : -108} 0)`"
        >
          <g v-if="subject.double">
            <path d="M37 58V47h41v11Z" fill="#a74631" />
            <path d="M41 51h35" stroke="var(--glow)" stroke-dasharray="4 2" stroke-width="4" />
          </g>
          <path d="M81 58V48q0-3 3-3h43l8 8v5Z" fill="#b35233" />
          <circle cx="131" cy="55" r="1.5" fill="var(--glow)" />
          <path d="M85 51h42" stroke="var(--glow)" stroke-dasharray="4 2" stroke-width="4" />
        </g>
      </g>
      <path d="M0 58l42 27 10 22 26 13H0ZM180 53l-33 23-14 26-29 18h76Z" />
    </g>
    <g v-else>
      <path d="M0 65q62 42 180-8v63H0Z" fill="var(--near)" />
      <path d="M0 84q45-8 90 5t90-9v40H0Z" />
      <path :d="art.pines" />
      <g :transform="`translate(${subject.x - 30} 65)`">
        <path d="M0 26V8L18-5h28L62 9v20Z" fill="#965535" />
        <path d="M18-9h30L64 9H33L17-4 0 10l-4-2Z" />
        <path d="M10 10h9v8h-9Zm28 4h7v8h-7Zm10 0h7v8h-7Z" fill="var(--glow)" />
        <path
          d="M22 25q10 2-6 10t8 20H-4q-12-12 13-20 15-6 13-10"
          fill="var(--mist)"
          opacity=".6"
        />
      </g>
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
  --zenith: #375784;
  --mist: #99a9be;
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

.cover:not(.original) {
  --far: #8ba7af;
  --middle: #587997;
  --near: #335b70;
  --water: #85b5bd;
  --deep: #3f7d91;
  --snow: #fff7dbac;
  --cloud: #fff6d7;
  --sail: #fff6d7;
  color: #1d4156;
}
.cover.lake {
  --zenith: #72b8d0;
  --mist: #fbe1b2;
}
.cover.reflection {
  --water: #e7ae78;
  --deep: #836873;
  --far: #c68c75;
  --middle: #a2756c;
  --near: #825b61;
  color: #43374d;
}
.halo {
  opacity: 0.74;
}
.dust {
  opacity: 0.46;
}
:root[data-sky='dusk'] .cover:not(.original) {
  --zenith: color-mix(in srgb, var(--tone) 20%, #786287);
  --mist: #ffb27e;
  --far: #b48281;
  --middle: #825c72;
  --near: #544159;
  --water: #ebaa80;
  --deep: #9e6474;
  --snow: #ffebbeab;
  --cloud: #ffe0a9;
  --sail: #fff3ba;
  color: #312a43;
}
.dark .cover:not(.original) {
  --zenith: #061631;
  --mist: color-mix(in srgb, var(--tone) 28%, #203b69);
  --far: #49618a;
  --middle: #263c64;
  --near: #132844;
  --water: #264572;
  --deep: #122943;
  --snow: #a2bcd754;
  --cloud: #586891;
  --sail: #8a97b4;
  color: #0a162d;
}
.dark .halo {
  opacity: 0.26;
}
.dark .dust {
  opacity: 0.95;
}
</style>
