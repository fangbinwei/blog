<template>
  <div class="horizon" aria-hidden="true">
    <!-- A continuous panorama. The contours extend past both ends for ultrawide screens. -->
    <svg
      viewBox="0 0 1440 174"
      preserveAspectRatio="xMidYMax meet"
      focusable="false"
      fill="currentColor"
    >
      <defs>
        <linearGradient id="sola-haze" x1="0" x2="0" y1="0" y2="1">
          <stop stop-color="currentColor" stop-opacity=".16" />
          <stop offset="1" stop-color="currentColor" stop-opacity="0" />
        </linearGradient>
        <linearGradient id="sola-water" x1="0" x2="0" y1="0" y2="1">
          <stop stop-color="currentColor" stop-opacity=".05" />
          <stop offset="1" stop-color="currentColor" stop-opacity=".17" />
        </linearGradient>
        <linearGradient id="sola-beam">
          <stop stop-color="#ffd897" stop-opacity="0" />
          <stop offset="1" stop-color="#ffd897" stop-opacity=".28" />
        </linearGradient>
        <linearGradient id="sola-evening" x1="0" x2="0" y1="0" y2="1">
          <stop stop-color="#ffce70" />
          <stop offset="1" stop-color="#e77756" />
        </linearGradient>
        <radialGradient id="sola-glow">
          <stop stop-color="#ffcc73" stop-opacity=".82" />
          <stop offset=".4" stop-color="#ffa772" stop-opacity=".35" />
          <stop offset="1" stop-color="#ffa185" stop-opacity="0" />
        </radialGradient>
        <path
          id="sola-fir"
          d="M0-44l2 9-1-1 4 8-3-1 5 9-4-1 5 7-4-1 6 9-5-2 6 7-10-3v4h-2v-4l-9 3 5-7-5 2 6-9-4 1 5-8-4 2 5-9-3 1 4-8-1 1z"
        />
        <g id="sola-copse">
          <use href="#sola-fir" transform="scale(.45)" />
          <use href="#sola-fir" transform="translate(7 -1) scale(.7)" />
          <use href="#sola-fir" transform="translate(15 -1) scale(.53)" />
          <use href="#sola-fir" transform="translate(24 -2) scale(.91)" />
          <use href="#sola-fir" transform="translate(31 -1) scale(.44)" />
          <use href="#sola-fir" transform="translate(39 -2) scale(.67)" />
        </g>
        <g id="sola-sea">
          <path
            fill="url(#sola-haze)"
            d="M-1800 116Q-210 104-45 98T174 87Q203 84 238 99L270 102 311 115Q416 116 473 104L520 98 579 101 625 90 681 99 707 95 735 107 773 110 794 116H-1800M951 116L987 109 1019 95 1054 89 1074 90 1117 78 1159 86 1221 71 1312 79 1430 47 3400 85V117Z"
          />
          <path
            opacity=".12"
            d="M-1800 117V94L-183 79 48 104 92 101 118 108 146 107 205 116ZM449 117l44-4 18-6 52-2 39-7 31 4 20-1 35 10 24 1 15 5ZM769 117l18-3 9-3 21 1 13 5ZM974 117l76-12 62-16 53 9 55-12 93 11 97-18 1990 6v32Z"
          />
          <path fill="url(#sola-water)" d="M-1800 117H3400V180H-1800Z" />
          <path
            class="line"
            opacity=".25"
            d="M98 130h55m12 0h16m166-7h43m91 12h107m9 0h12m56 18h19m26-10h53m-6-18h35m22 11h16m-92 25h76m29-14h13m-1-8h30m-21-14h49m33 8h22m-17 18h47m8-26h10m-55 37h23"
          />
          <path
            class="reflection"
            opacity=".53"
            d="M893 120h46l-33 1 18 1h-25l8-1zm12 5h36l-10 1h-27l-8 1h-10zm5 5h23l-18 1h-14zm-34 6h56l-33 1h-20zm25 4h51l-31 2h-12l5-1zm-6 9h30l-14 2h-12zm-17 7h17l-10 1z"
          />
        </g>
        <path
          id="sola-star"
          d="M0-4C.3-.8.7-.3 3.4 0 .7.3.3.8 0 4-.3.8-.7.3-3.4 0-.7-.3-.3-.8 0-4"
        />
      </defs>
      <ellipse class="dusk sun" cx="916" cy="51" rx="186" ry="76" fill="url(#sola-glow)" />
      <g class="skyline">
        <g class="day sun">
          <circle cx="916" cy="51" r="24" fill="#efb85b" opacity=".07" />
          <circle cx="916" cy="51" r="14" fill="#edb155" opacity=".58" />
        </g>
        <g class="dusk sun">
          <circle cx="916" cy="51" r="20" fill="url(#sola-evening)" />
          <path
            fill="#ffefd2"
            opacity=".62"
            d="M843 52q29-3 38-1l8-1 20 3h-48zm87-9 25-3 11 1 26 2z"
          />
        </g>
      </g>
      <path
        class="birds"
        opacity=".62"
        d="M976 45q5-2 9 2 2-6 9-6-7 2-9 9-3-4-9-5m24-12q4 0 6 2 2-4 7-4-5 2-7 6zM965 59q4-2 6 0 2-4 7-4-4 1-6 6z"
      />
      <g class="night" fill="#ffe3ab">
        <path d="M917 35a16 16 0 1 0 14 25 15 15 0 0 1-14-25" opacity=".84" />
        <g opacity=".52">
          <use href="#sola-star" x="796" y="30" />
          <use href="#sola-star" x="991" y="64" />
          <use href="#sola-star" x="1203" y="23" />
          <use href="#sola-star" x="416" y="51" />
          <circle
            v-for="(p, i) in [
              [98, 55],
              [328, 65],
              [525, 23],
              [601, 47],
              [754, 50],
              [819, 37],
              [855, 59],
              [976, 26],
              [1036, 48],
              [1140, 20],
              [1248, 52],
              [1361, 17]
            ]"
            :key="i"
            :cx="p[0]"
            :cy="p[1]"
            r="1"
          />
        </g>
      </g>

      <g class="scene summit">
        <path
          fill="url(#sola-haze)"
          d="M-1800 96L-163 83 -54 91 12 70 58 85 92 81 161 102 220 104 264 96 314 101 369 75 408 83 450 70 483 79 515 64 534 69 552 63 586 83 617 76 666 87 695 73 728 77 753 57 779 64 816 40 841 61 850 59 882 81 910 88 942 78 974 87 1012 66 1029 69 1075 42 1095 52 1115 47 1174 83 1232 53 1261 61 1298 40 1316 46 1377 29 1462 53 3400 75V167H-1800Z"
        />
        <path
          class="paper"
          opacity=".76"
          d="M753 57l-13 18 12-9 5 4 7-4zm62-16-29 28 16-9 8 1-4 11 14-16 12 6-9-11zm258 3-32 29 22-11 8 4-2-8 10-3 4-7zm42 4-19 17 15-8 5 7z"
        />
        <path
          opacity=".09"
          d="M-1800 133L-46 91 107 116 220 112 264 118 339 95 372 91 450 107 528 93 612 103 666 81 736 97 779 91 872 106 936 97 977 105 1030 81 1078 94 1141 77 1232 94 1294 74 1408 78 1483 96 3400 96V180H-1800Z"
        />
        <path
          opacity=".12"
          d="M-1800 112L-63 106 72 115 128 104 237 131 311 118 352 121 409 110 510 127 613 118 656 105 690 110 725 105 805 114 889 134 1017 103 1087 111 1149 91 1202 101 1354 62 3400 108V180H-1800Z"
        />
        <path
          class="river"
          d="M953 104q-82 10-22 13c53 3 23 9-35 15s-35 14 1 18q39 7-11 26h-63q114-20 19-28c-50-7-29-11 62-20 50-5 52-8 15-10s-36-8 34-14"
        />
        <g opacity=".17">
          <path
            d="M-1800 125L-51 104 37 120 128 114 190 137 300 142 430 117 493 120 611 142 680 125 729 134 843 143 946 172 951 180H-1800Z"
          />
          <use href="#sola-copse" transform="translate(110 124) scale(1.2)" />
          <use href="#sola-copse" transform="translate(164 136) scale(.72)" />
          <use href="#sola-copse" transform="translate(404 123) scale(.81)" />
          <use href="#sola-copse" transform="translate(676 132) scale(.69)" />
          <use href="#sola-copse" transform="translate(702 136) scale(.56)" />
          <use href="#sola-copse" transform="translate(765 142) scale(.49)" />
        </g>
        <g opacity=".43">
          <path
            d="M835 182l69-20 43-5 64-20 21-4 17-17 41-7 18 2 27 8 54-14 39 4 73-20 101-3 68-15 1930 19v95z"
          />
          <use href="#sola-copse" transform="translate(917 165) scale(.84)" />
          <use href="#sola-copse" transform="translate(959 159) scale(1.09)" />
          <use href="#sola-copse" transform="translate(1147 120) scale(.9)" />
          <use href="#sola-fir" transform="translate(1189 118) scale(1.5)" />
          <use href="#sola-copse" transform="translate(1190 118) scale(1.9)" />
          <use href="#sola-copse" transform="translate(1272 111) scale(1.37)" />
          <use href="#sola-copse" transform="translate(1340 102) scale(1.89)" />
        </g>
        <path
          opacity=".28"
          d="M-1800 129L-12 121 59 141 115 130 206 154 259 158 305 148 392 158 624 180H-1800ZM914 180l79-26 41-4 33-29-4 14 28-17-7 17 48-14 30 7 68-6 112-30 130-6 1928 8v86z"
        />
        <g transform="translate(1093 110)">
          <path d="M-5-13h8l1 13H1L0-10-3 0h-4z" />
          <path d="M-3-29q-4-1-4 7l-1 8 2 1 2-7-1 9 13 1-3-14-3-4z" fill="#d99b34" />
          <circle cy="-31" r="4.6" fill="#e5aa47" />
          <rect x="-2" y="-27" width="8" height="12" rx="2" fill="#715540" />
          <path d="M-1-23h6" stroke="#d09e60" />
          <circle class="dusk" cx="-7.5" cy="-10" r="10" fill="url(#sola-glow)" />
          <circle class="shine" cx="-7.5" cy="-10" r="2.1" />
        </g>
      </g>

      <g class="scene headland">
        <use href="#sola-sea" />
        <path
          class="dusk"
          fill="#fff2be"
          d="M897 117h38l-10 2h-21zm-12 6h40l-15 2h-11zm28 5h28l-8 1h-14zm-18 6h36l-15 2h-13zm10 9h27l-8 2h-12zm-17 8h20l-12 1z"
        />
        <path fill="url(#sola-beam)" class="night" d="M1118 45L960 36v31l158-19z" />
        <g opacity=".32">
          <path
            d="M-1800 95L-88 80 33 96 80 99 117 115 169 122 217 141 256 145 290 153 223 158 87 157 31 177H-1800ZM922 169l45-13 21-1 32-28 19-4 15-10 31-4 13-9 59-1 73 20 65-20 71 5 51-19 1883 3v90H922Z"
          />
          <path d="M317 156l21-5 17 3 9 3zM889 164l16-6 14 2 5 4z" />
          <use href="#sola-copse" transform="translate(1230 123) scale(1.47)" />
          <use href="#sola-copse" transform="translate(1294 107) scale(.98)" />
          <use href="#sola-copse" transform="translate(57 105) scale(1.35)" />
        </g>
        <path
          opacity=".28"
          d="M-1800 109L39 117 122 137 142 148 214 159 299 177H-1800ZM974 180l23-19 24-8 19-23 17-9-8 17 27-27 29-4-16 17 40-18 69 14 57 11 124-14 107-19 1914 5v77Z"
        />
        <g transform="translate(1118 101)">
          <path d="M-10 1l4-47H6l4 47Z" class="paper" />
          <path
            opacity=".85"
            d="M-11 0l5-47H6l5 47h-4L4-44h-8L-8 0ZM-9-9l1-8H8l1 8zM-7-31l1-8H6l1 8zM-10-46v-3h20v3L6-43H-6ZM-9-60l8-6v-5h2v5l8 6z"
          />
          <path class="line" d="M-10-49v-4h20v4m-16 0v-11H6v11m-8-10v8m4-8v8" />
          <circle class="dusk" cy="-55" r="15" fill="url(#sola-glow)" />
          <path class="shine" d="M-2-59h4v7h-4zM-2-27h3v5h-3zM-2-6h4v6h-4z" />
          <path opacity=".78" d="M15 1v-16l12-8h24l11 9H50V1Z" />
          <path class="paper" d="M16 1v-15l10-7 9 7V1Z" />
          <path class="shine" d="M38-11h4v5h-4zm7 0h3v5h-3z" />
          <path d="M23-8h5v9h-5zM45-26h4v6h-4z" />
        </g>
        <g opacity=".58" transform="translate(842 131)">
          <path d="M-13 0h26l-4 4H-8zM0-3h-11L0-21zM2-3v-14l8 14z" />
          <path class="line" d="M-18 7h24m-9 3h11" />
        </g>
      </g>

      <g class="scene rail">
        <use href="#sola-sea" />
        <g class="dusk">
          <path opacity=".14" d="M613 117l52-9 42-13 28 12 38 3 21 6z" />
          <path
            fill="#fff2be"
            d="M735 118h41l-12 2h-20zm8 6h26l-6 1h-16zm-14 4h38l-8 2h-11zm18 6h22l-8 2h-9zm-14 5h14l-3 1h-8z"
          />
        </g>
        <path
          opacity=".12"
          d="M-1800 79L-13 74 48 92 153 96 220 122H-1800ZM936 132l76-23 33-3 69-36 49-8 26-13 38 7 48-20 39-2 111-31 1975 34v125Z"
        />
        <g opacity=".27">
          <path
            d="M-1800 111L-117 93 5 111 90 117 142 131 189 134 227 150 313 154 469 178H-1800ZM601 180l74-16 42-1 11-12 44-11 33-23 75-8 62 1 62-6 71-12 36-4 99-16 82-21 113 16 1925 4v110Z"
          />
          <use href="#sola-copse" transform="translate(795 123) scale(.68)" />
          <use href="#sola-copse" transform="translate(868 117) scale(.88)" />
          <use href="#sola-copse" transform="translate(1170 85) scale(.97)" />
        </g>
        <path
          opacity=".31"
          d="M630 179l76-9 60-6 45-12 17-14 61-19 39-1 122 3 372 14 1978 10v35z"
        />
        <path
          class="line"
          opacity=".66"
          d="M869 114q38-7 93-4l1530 68M882 115l1530 63M874 91Q920 88 972 78q95-3 217-35 119 19 251-6 92-6 197-41"
        />
        <path
          opacity=".64"
          d="M1187 129V39h4v90Zm-11-85v-2h26v2zm-206 68V74h2v38zm-7-33v-2h17v2zM895 111V87h1v24zm-4-21v-1h10v1Z"
        />
        <path
          opacity=".62"
          d="M-1800 120L2 138 55 133 131 164 218 180H-1800ZM856 178l66-36 42-8 113 9 81 7 106-22 121-13 118-4 1897-3v78z"
        />
        <g transform="translate(1015 83) rotate(2.5)">
          <path d="M0 30V9q0-5 5-5h98q14 0 14 6v20Z" fill="#bc6651" />
          <path d="M0 20V9q0-5 5-5h98q14 0 14 6v10z" class="carriage" />
          <path
            d="M1 6l5-4h15V0h14v2h23V0h15v2h30q9 0 13 5zM2 30h113v3H2zM8 33h15v3H8zm66 0h15v3H74zm23 0h13v3H97z"
          />
          <path d="M94 6v23M35 1l7-6-8-5h-8l-7 5 7 6" class="line" />
          <path
            class="window"
            d="M5 9h7v9H5zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h7v9h-7zm10 0h5v9h-5zm12 0h7v9h-7zm10 0h7v9h-7z"
          />
          <circle class="shine" cx="105" cy="5" r="2.7" />
          <circle class="shine" cx="98" cy="24" r="1.5" />
          <circle class="shine" cx="112" cy="24" r="1.5" />
        </g>
        <path
          class="line"
          opacity=".67"
          d="M902 170l-10-19 12 15 1-23 4 25 11-16-9 22m360-3-15-25 17 21 3-27 1 29 11-13-7 16"
        />
      </g>

      <g class="scene air">
        <path
          fill="url(#sola-haze)"
          d="M-1800 106H-210Q-163 43-116 87T-64 86Q-32 33 7 74q32-24 53 6 48-2 61 30 31-17 57 2 53-25 80 4 43-31 83-9 36-60 97-23 18-16 55-9 24-11 45 8 65-55 117 7 49-23 67 8 37-33 74-3 34-14 59 10 62-30 114 0 31-16 62 12 39-13 67 8 45-40 86-26 18-44 63-42 27-32 60-18 28-35 79-16 62-28 115 10H3400V180H-1800Z"
        />
        <path
          opacity=".12"
          d="M-1800 104H-126Q-92 75-41 98T14 93q17-30 53-9 53-37 99 20 32-10 53 15 96-20 134 13 32-40 87-14 67-36 113-4 19-12 55 0 40-29 69 0 24-4 41 4 35-18 64 7 37-14 85 9 42-38 81-26 27-17 57 12 45-6 68 19 38-15 60-12 27-32 58-18 22-42 59-40 46-32 95-5 35-8 54 5H3400V180H-1800Z"
        />
        <path
          opacity=".18"
          d="M-1800 130H-147Q-112 95-46 130q52-37 96-14 23-8 40 4 17-14 46 8 42-16 61 10 47-14 78 14 11-7 31-6 30-37 86-7 26-12 41 4 53-10 95 12 31-35 76-6 20-16 55-12 61-54 116-8 13-11 35 1 63-11 91 23 72-33 112-6 51-14 92 12 33-36 61-28 15-15 39-10 45-39 68-13 26-21 68-16 52-30 117-9H3400V180H-1800Z"
        />
        <path
          opacity=".23"
          d="M-1800 142H-4q31-15 57-6 54-21 116 14 42-10 76 14 57-19 142 12H-1800ZM683 178q29-38 63-25 21-13 57 7 39-8 64 18zm316 1q52-26 105-14 19-18 53-16 43-37 72-21 58-41 94-26 38-16 95-5H3400v82z"
        />
        <g transform="translate(1097 51) rotate(-5)">
          <path
            opacity=".64"
            d="M49-8l19-10h8l-6 12-20 6zm2 6 25 3-4 4-22-2zm-1 7 16 5 6 10-11-2z"
          />
          <path d="M-63 0Q-37-37 29-21q19 4 28 21-9 19-28 22Q-37 37-63 0" fill="#d2a464" />
          <path opacity=".6" d="M-63 0H57Q34 30-30 20Z" />
          <path
            fill="#a76349"
            opacity=".74"
            d="M-34-18q-9 18 0 36l7 2q-10-20 0-40zM14-23q11 22 0 46l7-1q10-22 0-44z"
          />
          <path
            class="line"
            d="M-63 0H57M-56-6Q-3-27 53-6M-54 6Q0 29 53 6M-37 15l11 26m3-22 4 24M8 22v22m25-24-6 19M47 12l-15 29M-2-24v-12"
          />
          <path
            d="M-2-36q8-3 17 1l-6 1 6 3-17-1zm-42 70q34 9 83 2-3 13-22 15h-40q-12-2-21-17zm31 4v-9H21l6 9z"
          />
          <path class="shine" d="M-8 32h5v4h-5zm9 0h5v4H1zm9 0h5v4h-5z" />
        </g>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.horizon {
  --height: clamp(104px, 12vw, 210px);
  --width: max(100%, calc(8.276 * var(--height)));
  height: var(--height);
  flex: none;
  overflow: hidden;
  pointer-events: none;
  color: var(--horizon-ink);
  --light: #ecd9b3;
  --glass: var(--horizon-ink);
  --carriage: #ecd7ae;
}
.horizon svg {
  position: relative;
  display: block;
  height: 100%;
  width: var(--width);
  max-width: none;
  /* Keep the two focal points visible in narrow windows. */
  left: calc((100% - var(--width)) * 0.76);
}
.line {
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.shine {
  fill: var(--light);
}
.reflection {
  fill: var(--glint, var(--light));
}
.window {
  fill: var(--glass);
}
.paper,
.river {
  fill: var(--paper);
}
.river {
  opacity: 0.78;
}
.dark .river {
  fill: #abbed4;
  opacity: 0.32;
}
.carriage {
  fill: var(--carriage);
}
.dark .horizon {
  --light: #ffda91;
  --glass: #ffdb93;
  --carriage: #655852;
}
:root[data-sky='dusk'] .horizon {
  --light: #ffe293;
  --glass: #ffdf9d;
  --carriage: #785855;
  --glint: #e99459;
}
:root[data-sky='dusk'] .river {
  fill: #ffe7b5;
}
:root[data-sky='dusk'][data-scene='rail'] .horizon {
  --glint: transparent;
}
/* Trace only the ridgeline behind the sun. Matching path commands let scenes interpolate. */
.horizon {
  --sunset-x: -4px;
  --sunset-y: 25px;
  --ridge: path('M640 0H1040V78H942Q926 83 910 88Q896 84.5 882 81H640Z');
}
:root[data-scene='headland'] .horizon {
  --sunset-x: 0px;
  --sunset-y: 55px;
  --ridge: path('M640 0H1040V117H942Q926 117 910 117Q896 117 882 117H640Z');
}
:root[data-scene='rail'] .horizon {
  --sunset-x: -160px;
  --sunset-y: 47px;
  --ridge: path('M640 0H1040V116H794Q783.5 113 773 110Q754 108.5 735 107H640Z');
}
:root[data-scene='air'] .horizon {
  --sunset-x: 0px;
  --sunset-y: 29px;
  --ridge: path('M640 0H1040V105H969Q939 90 912 90Q885 90 855 105H640Z');
}
.skyline {
  clip-path: var(--ridge) view-box;
}
:root[data-sky='dusk'] .sun {
  transform: translate(var(--sunset-x), var(--sunset-y));
}
.dark .sun {
  transform: translate(var(--sunset-x), 88px);
}
.scene,
.dusk,
.night,
:root[data-sky='dusk'] .day,
.dark .birds,
.dark .day {
  visibility: hidden;
  opacity: 0;
}
:root:is([data-scene='summit'], :not([data-scene])) .summit,
:root[data-scene='headland'] .headland,
:root[data-scene='air'] .air,
:root[data-scene='rail'] .rail,
:root[data-sky='dusk'] .dusk,
.dark .night {
  visibility: visible;
  opacity: 1;
}
@media (prefers-reduced-motion: no-preference) {
  .horizon {
    transition: color 0.54s;
  }
  .skyline {
    transition: clip-path 0.75s;
  }
  .paper,
  .river,
  .shine,
  .window,
  .carriage,
  .reflection {
    transition:
      fill 0.54s,
      opacity 0.54s;
  }
  .scene,
  .birds,
  .day,
  .dusk,
  .night {
    transition:
      opacity 0.54s,
      visibility 0.54s,
      transform 0.75s;
  }
}
</style>
