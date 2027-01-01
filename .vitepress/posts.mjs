const sceneCovers = new Map([
  ['air', 'air'],
  ['headland', 'headland'],
  ['rail', 'bridge'],
  ['summit', 'ridges']
])
const categoryCovers = new Map([
  ['Vue', 'lake'],
  ['JavaScript', 'reflection'],
  ['算法', 'stars'],
  ['工程化', 'bridge'],
  ['webpack', 'bridge'],
  ['Node.js', 'bridge'],
  ['AI', 'air'],
  ['随笔', 'cabin']
])
const themes = new Set([...sceneCovers.values(), ...categoryCovers.values()])

function articleCover({ cover, scene, category }, url) {
  if (cover === 'original') {
    if (scene !== 'air' && scene !== 'headland')
      throw Error('Original cover requires scene air or headland: ' + url)
    return { theme: scene, seed: url, original: true }
  }
  if (cover !== undefined && (!cover || typeof cover !== 'object' || Array.isArray(cover)))
    throw Error('Expected a cover object: ' + url)

  const { theme = sceneCovers.get(scene) ?? categoryCovers.get(category) ?? 'cabin', seed = url } =
    cover ?? {}
  if (!themes.has(theme))
    throw Error(`Unknown cover.theme for ${url}. Choose one of ${[...themes].join(', ')}`)
  if (!(typeof seed === 'string' && seed.trim()) && !Number.isSafeInteger(seed))
    throw Error('Expected a nonempty string or safe integer for cover.seed: ' + url)
  return { theme, seed: String(seed) }
}

export function listPosts(pages) {
  return pages
    .filter(({ frontmatter: f }) => !f.layout && !f.archived)
    .map(({ frontmatter: f, url }) => {
      const { title, category, description, date } = f
      if (
        !title ||
        !category ||
        !description ||
        typeof date !== 'string' ||
        !/^\d{4}-\d\d-\d\d$/.test(date) ||
        Number.isNaN(Date.parse(date))
      )
        throw Error('Missing article metadata: ' + url)
      return {
        title,
        description,
        date,
        category,
        url,
        author: f.author,
        scene: f.scene,
        cover: articleCover(f, url.endsWith('.html') ? url : url + '.html'),
        interactive: f.interactive === true
      }
    })
    .sort((a, b) => b.date.localeCompare(a.date) || a.url.localeCompare(b.url))
}
