// All coordinates use the cover's 180 × 120 viewBox. Each layer has its own
// stream so adding a tree cannot move a boat or change the constellation.
function random(key) {
  let state = 2166136261
  for (const char of key) state = Math.imul(state ^ char.codePointAt(0), 16777619)
  return (low = 0, high = 1) => {
    state = (state + 0x6d2b79f5) | 0
    let t = Math.imul(state ^ (state >>> 15), 1 | state)
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t)
    return low + (high - low) * (((t ^ (t >>> 14)) >>> 0) / 4294967296)
  }
}

const round = (n) => Math.round(n * 10) / 10
const pair = (x, y) => round(x) + ' ' + round(y)
const repeat = (count, part) => Array.from({ length: count }, (_, i) => part(i)).join('')

// Work from the left, then mirror the layout. Leave room for the hull, the
// sun and the ten units trimmed from each side on narrow screens.
function layout(r, theme) {
  const air = theme === 'air'
  const left = r() < 0.5
  const distance = round(air ? r(133, 155) : r(117, 147))
  const sun = { x: round(left ? distance : 180 - distance), y: round(air ? r(20, 48) : r(20, 41)) }
  const f = r(),
    h = r(),
    weight = r()
  sun.radius = round(r(8, 12))
  let scale, x, y
  if (air) {
    scale = Math.min(Math.round(58 + 41 * weight), Math.floor(((distance - 32) * 100) / 115)) / 100
    const margin = 11 + 63 * scale
    const limit = distance - 20 - 52 * scale
    x = margin + (limit - margin) * f
    y = 11 + 39 * scale + h * (86 - 84 * scale)
  } else {
    scale = round(theme === 'reflection' ? 0.94 + 0.48 * weight : 0.63 + 0.71 * weight)
    x = 47 + 41 * f
    y = 82.5 + 10 * (scale - 0.6) + r(0, 3)
  }
  return {
    sun,
    subject: { x: round(left ? x : 180 - x), y: round(y), scale, facing: left ? -1 : 1 }
  }
}

function ridge(r, base, amplitude, opening) {
  const points = []
  for (let x = -12; x < 205; x += r(12, 26)) {
    // A lower saddle lets the sun rise behind the peaks.
    const offset = Math.max(0, 1 - Math.abs(x - opening) / 33)
    points.push([round(x), round(base - r(3, amplitude) + 9 * offset)])
  }
  points.push([210, base])
  let caps = ''
  for (let i = 1; i < points.length - 1; i++) {
    const [x, y] = points[i],
      [l, u] = points[i - 1],
      [a, b] = points[i + 1]
    if (y > u - 5 || y > b - 5) continue
    const dx = (a - x) * 0.55,
      dy = (b - y) * 0.55,
      w = (x - l) * 0.55,
      h = (u - y) * 0.55
    caps +=
      'M' +
      pair(x, y) +
      'l' +
      [-w, h, w * 0.68, -h * 0.5, w * 0.31, h * 0.29, dx * 0.32, -dy * 0.39, dx * 0.69, dy * 0.56]
        .map(round)
        .join(' ') +
      'Z'
  }
  return { d: 'M' + points.map(([x, y]) => pair(x, y)).join('L') + 'V124H-12Z', caps }
}

// Combine the silhouettes into a single path per plane instead of adding a
// separate DOM node for each tree, star or reflected stroke.
function forest(r, x, y, width, rise, height) {
  return repeat(12, (i) => {
    const t = (i + r()) / 12
    const h = round(height * r(0.45, 1) * (1 - t * 0.55)),
      w = round(h * 0.24)
    return (
      'M' +
      pair(x + width * t, y + rise * t) +
      'l' +
      [
        -w,
        0,
        w * 0.56,
        -h * 0.41,
        -w * 0.31,
        0,
        w * 0.75,
        -h * 0.59,
        w * 0.75,
        h * 0.59,
        -w * 0.31,
        0,
        w * 0.56,
        h * 0.41
      ]
        .map(round)
        .join(' ') +
      'Z'
    )
  })
}

function cloudBank(r, level) {
  let x = -18,
    y = round(level + r(-4, 5)),
    d = 'M' + pair(x, y),
    group = 0
  const bowl = r(45, 135),
    slope = r(-0.09, 0.09)
  while (x < 183) {
    const width = round(group++ % 3 === 0 ? r(27, 57) : r(7, 23))
    const next = round(
      level - 6 + 9 * Math.cos((x + width - bowl) * 0.029) + (x - 90) * slope + r(-2, 2)
    )
    const rise = r(0.08, 0.3) * width,
      dy = next - y
    d += 'c' + [width * 0.15, -rise, width * 0.74, dy - rise * 1.13, width, dy].map(round).join(' ')
    x += width
    y = next
  }
  return d + 'V144H-60Z'
}

// Use the opposite bank to the sun for the tallest snow peak.
function alpine(r, sunX) {
  const x = round(sunX < 90 ? r(102, 133) : r(47, 78))
  const y = round(r(25, 42))
  const shoulder = round(r(13, 20))
  const side = sunX < 90 ? -1 : 1
  return {
    transform: `translate(${x} ${y}) scale(${side} 1)`,
    d: 'M-85 56l29-21 19-17 10 7L0 0l16 ' + shoulder + ' 7 -5 38 34 24 18V70H-85Z',
    shade: 'M0 0l-6 19 6 4 -9 7 15 20-44-12Z',
    caps:
      'M-49 29l12-11 10 7 -8 -2 -3 3 -1 -3ZM-22 20L0 0l16 ' +
      shoulder +
      ' 7 -5 13 12-13 -5 -7 6 -8 -9-4 2L0 9l-8 8-2 -3Z'
  }
}

function water(r, sunX, horizon) {
  const waves = repeat(30, () => 'M' + pair(r(0, 176), r(horizon, 119)) + 'h' + round(r(2, 13)))
  const reflection = repeat(horizon === 80 ? 9 : 13, (i) => {
    const w = r(5, 20) * (1 - i * 0.035)
    return 'M' + pair(sunX - w / 2 + r(-5, 5), horizon + 3 + i * 2) + 'h' + round(w)
  })
  return { waves, reflection, horizon }
}

function lakeside(r) {
  let banks = '',
    trees = '',
    near = '',
    foregroundTrees = ''
  for (const side of [0, 180]) {
    const sign = side ? -1 : 1
    const w = sign * r(21, 37)
    banks += 'M' + side + ' 82v-11l' + pair(w, 11) + 'Z'
    trees += forest(r, side, 73, w, 9, 21)
    const spread = sign * r(37, 83),
      rise = r(10, 19)
    const start = 120 - rise
    near +=
      'M' +
      side +
      ' 122V' +
      round(start) +
      'q' +
      pair(spread * 0.48, 1) +
      ' ' +
      pair(spread, rise) +
      'v3Z'
    foregroundTrees += forest(
      r,
      side,
      start + 2,
      Math.sign(spread) * Math.min(24, Math.abs(spread) * 0.4),
      rise * 0.21,
      24
    )
  }
  return { banks, trees, near, foregroundTrees }
}

function constellation(r) {
  const points = Array.from({ length: 6 }, (_, i) => [
    round(24 + i * 26 + r(-5, 5)),
    round(i % 2 ? r(14, 28) : r(34, 48))
  ])
  return {
    points,
    lines:
      'M' +
      points.map(([x, y]) => pair(x, y)).join('L') +
      'M' +
      points[1].join(' ') +
      'L' +
      points[3].join(' ') +
      'L' +
      points[5].join(' ')
  }
}

export function coverArt({ theme, seed }) {
  const layer = (name) => random('sola/v1/' + theme + '/' + seed + '#' + name)
  const { sun, subject } = layout(layer('layout'), theme)
  const air = theme === 'air',
    sea = theme === 'reflection',
    stars = theme === 'stars'
  if (theme === 'headland') sun.y = round(44 + sun.y * 0.25)
  if (theme === 'bridge') {
    sun.y = round(sun.y * 0.76)
    const track = layer('track')
    subject.slope = round(track(-5.5, 5.5))
    subject.double = layer('detail')() > 0.76
    subject.truss = subject.double || layer('structure')() < 0.4
    if (subject.double) subject.x = round(77 + (subject.x - 47) * 0.3)
  }
  if (sea) {
    sun.y += 13
    sun.radius += 3
  }
  const r = layer('stars')
  const art = {
    sun,
    subject,
    stars: repeat(23, () => 'M' + pair(r(4, 176), r(3, 54)) + 'h.1'),
    far: ridge(
      layer('range0'),
      air ? 85 : stars ? 90 : 74,
      air ? 25 : sea || theme === 'headland' ? 17 : 32,
      sun.x
    ),
    mid: ridge(layer('range1'), air ? 94 : stars ? 91 : 80, air ? 20 : 18, sun.x)
  }
  if (air) {
    art.clouds = [91, 101, 111, 126].map((level, i) => cloudBank(layer('clouds' + i), level))
  }
  if (sea || theme === 'lake' || theme === 'headland') {
    art.water = water(layer('water'), sun.x, theme === 'headland' ? 74 : sea ? 69 : 80)
    if (theme === 'lake') {
      art.lake = lakeside(layer('pines'))
      art.alps = alpine(layer('alps'), sun.x)
      const focus = layer('focus')()
      art.lake.motif = focus < 0.39 ? 'canoe' : focus < 0.63 ? 'sail' : 'lodge'
    }
  }
  if (stars) art.constellation = constellation(layer('nodes'))
  if (stars || theme === 'ridges' || theme === 'cabin' || air) {
    const trees = layer('trees')
    art.pines = forest(trees, 0, 93, 45, 6, 27) + forest(trees, 180, 93, -42, 6, 28)
  }
  return art
}
