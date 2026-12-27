// Keep identifiers intact. Overlapping Chinese pairs work offline without a
// dictionary download, even on browsers with different word segmenters.
const equivalents = [
  ['瀑布', 'waterfall'],
  ['熔断', '短路', '停止', '中断', 'bailresult', 'bail'],
  ['代理', 'proxy'],
  ['响应式', 'reactive'],
  ['螺旋桨', '桨叶'],
  ['日落', '落日', '太阳'],
  ['月升', '月亮'],
  ['动画', '动效'],
  ['钩子', 'hook'],
  ['插件', 'plugin']
]
const normalize = (s) => s.normalize('NFKC').toLowerCase()
function concepts(q) {
  let plain = q.replace(
    /为什么|怎么回事|怎么样|怎样|怎么|什么|请问|如何|哪些|是不是|能不能|到底|一个|一下|时候|可以|发生|知道|解释|告诉我|有没有|应该|如果|中途|[的了吗呢啊会让]/g,
    ' '
  )
  const groups = []
  for (const set of equivalents) {
    const match = set.filter((word) => /^\p{Script=Han}/u.test(word) && plain.includes(word))
    if (match.length) {
      for (const word of match) plain = plain.replaceAll(word, ' ')
      groups.push(set)
    }
  }
  const pieces = plain.match(/[a-z_$][\w$]*(?:\.[\w$]+)*|\d+(?:\.\d+)*|[\p{Script=Han}]+/gu) || []
  const terms = new Set()
  for (const s of pieces) {
    if (s.length < 2) continue
    if (s.length > 2 && /^\p{Script=Han}/u.test(s)) {
      for (let i = 0; i < s.length - 1; i++) terms.add(s.slice(i, i + 2))
    } else terms.add(s)
  }
  return [...groups, ...Array.from(terms, (word) => [word])].slice(0, 18)
}

const contains = (s, group) => group.some((word) => s.includes(word))
function weightTerms(query, rows) {
  const weighted = []
  for (const words of concepts(query)) {
    let n = 0
    for (const row of rows) if (contains(row.all, words)) n++
    weighted.push({
      words,
      weight: n ? 1 + Math.log((rows.length + 1) / (n + 1)) : 1.5,
      identifier: /^[a-z_$]/.test(words[0])
    })
  }
  return weighted
}

// Use one continuous passage from the actual section. Do not splice
// unrelated sentences into what might look like a generated answer.
function passage(item, q, hits) {
  let best = '',
    strength = -1,
    at = 0
  const lines = item.text.split('\n')
  for (const [i, line] of lines.entries()) {
    const text = normalize(line)
    if (!text || text === normalize(item.title) || line === item.author) continue
    const exact = text.indexOf(q)
    let score = exact < 0 ? 0 : 12,
      first = exact
    for (const { words, weight } of hits) {
      for (const word of words) {
        const i = text.indexOf(word)
        if (i < 0) continue
        if (first < 0 || i < first) first = i
        score += weight
        break
      }
    }
    if (
      score > 0 &&
      /[\u4e00-\u9fff]{3,}/.test(line) &&
      !/^(?:function|const |var |let |\/\/|class )/.test(line)
    )
      score *= 1.35
    if (
      /^\w*(function |const |var |let |Tapable\.prototype\.)/.test(line) ||
      /[{};].*[{};]/.test(line)
    )
      score *= 0.35
    const explanation = line.endsWith('？') && lines[i + 1]?.length > 15
    if ((line.endsWith('？') && !explanation) || line.length < 7) score *= 0.45
    if (line.length >= 32 && /[。！？.]$/.test(line)) score *= 1.15
    if (score > strength) {
      strength = score
      best = explanation ? line + '\n' + lines[i + 1] : line
      at = exact >= 0 ? exact : Math.max(0, first)
    }
  }
  const start = best.length > 120 && at > 48 ? at - 34 : 0
  return (
    (start ? '…' : '') + best.slice(start, start + 120) + (best.length > start + 120 ? '…' : '')
  )
}

export function createRetriever(items) {
  const rows = items.map((item) => {
    const title = normalize(item.title),
      heading = normalize(item.heading || ''),
      text = normalize(item.text)
    return { item, title, heading, text, all: [title, heading, text].join(' ') }
  })
  return function search(input) {
    const q = normalize(input.trim()).slice(0, 140)
    if (!q) return items.filter((x) => !x.heading).slice(0, 8)
    const terms = weightTerms(q, rows)
    const total = terms.reduce((sum, t) => sum + t.weight, 0)
    const found = []
    for (const { item, title, heading, text } of rows) {
      const exact =
        !heading && title.includes(q) ? 3 : heading.includes(q) ? 2 : text.includes(q) ? 1 : 0
      let score = 0,
        coverage = 0,
        inSection = 0,
        missingId = false
      const hits = []
      for (const term of terms) {
        const t = contains(title, term.words),
          h = contains(heading, term.words),
          b = contains(text, term.words)
        if (!t && !h && !b) {
          if (term.identifier) missingId = true
          continue
        }
        hits.push(term)
        coverage += term.weight
        if (h || b) inSection++
        score += term.weight * ((h ? 1.45 : 0) + (t ? (heading ? 1.1 : 1.75) : 0) + (b ? 1 : 0))
      }
      if (
        !exact &&
        (!total ||
          missingId ||
          coverage / total < 0.6 ||
          (!inSection && heading) ||
          (terms.length > 1 && hits.length < 2))
      )
        continue
      found.push({ item, score: exact * 100 + (total ? score / total : 0), hits })
    }
    found.sort((a, b) => b.score - a.score)
    return found.slice(0, 30).map(({ item, hits }) => ({
      ...item,
      preview: passage(item, q, hits),
      words: [q, ...hits.flatMap((t) => t.words)]
    }))
  }
}

// Split for Vue text nodes instead of interpolating search input as HTML.
export function fragments(text, words = []) {
  const source = text.toLowerCase(),
    marks = new Uint8Array(text.length)
  for (const word of words) {
    if (!word) continue
    let pos = source.indexOf(word)
    while (pos !== -1) {
      marks.fill(1, pos, pos + word.length)
      pos = source.indexOf(word, pos + word.length)
    }
  }
  const parts = []
  for (let i = 0; i < text.length;) {
    let j = i + 1
    while (j < text.length && marks[j] === marks[i]) j++
    parts.push({ hit: Boolean(marks[i]), text: text.slice(i, j) })
    i = j
  }
  return parts
}
