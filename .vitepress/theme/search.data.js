import { createContentLoader } from 'vitepress'
import { projects } from './site.js'
import { searchSections } from '../searchSections.mjs'

// Splitting at actual rendered headings also respects explicit legacy IDs.
export default createContentLoader('**/*.md', {
  render: true,
  transform(pages) {
    const results = []
    const latest = pages.toSorted((a, b) =>
      String(b.frontmatter.date || '').localeCompare(String(a.frontmatter.date || ''))
    )
    for (const { html, frontmatter: f, url } of latest) {
      if (f.archived || f.search === false || !f.title || f.layout === 'archive') continue
      if (f.layout === 'projects' && !projects.length) continue
      results.push(...searchSections(html, url, f))
    }
    return results
  }
})
