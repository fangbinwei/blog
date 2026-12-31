export const seasonNames = { spring: '春', summer: '夏', autumn: '秋', winter: '冬' }
export const seasonIds = Object.keys(seasonNames)

// Match the CSS request even if a browser has cached an older render.
export function sceneImage(phase, id, thumbnail = false, season = 'summer') {
  const suffix = season === 'summer' ? '' : '-' + season
  const updated = id === 'headland' || id === 'air' || (id === 'summit' && season === 'winter')
  return `${thumbnail ? '/scenes/' : '/'}${phase}-${id}${suffix}.webp?v=${updated ? 4 : 3}`
}

// A change to the propeller sheet layout requires a fresh URL and matching GLSL.
export const motionSheet = { url: '/air-motion.webp?v=97', width: 1944, height: 1728 }

export function airAsset(name, season = 'summer') {
  if (season === 'summer' && name === 'motion') return motionSheet.url
  const suffix = season === 'summer' ? '' : '-' + season
  return `/air-${name}${suffix}.webp?v=2`
}
