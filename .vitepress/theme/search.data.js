import { createContentLoader } from 'vitepress'
import { parseHTML } from 'linkedom'
import { projects } from './site.js'

// Splitting at actual rendered headings also respects explicit legacy IDs.
export default createContentLoader('**/*.md', {
  render: true,
  transform(pages) {
    const results = []
    for (const { html, frontmatter: f, url } of pages) {
      if (f.archived || f.search === false || !f.title || f.layout === 'archive') continue
      if (f.layout === 'projects' && !projects.length) continue
      const { document } = parseHTML('<main>' + html + '</main>')
      for (const node of document.querySelectorAll(
        'script,style,.line-numbers-wrapper,.header-anchor,.copy'
      ))
        node.remove()
      let part = {
        url,
        title: f.title,
        text: [f.description, f.category].filter(Boolean).join(' ')
      }
      results.push(part)
      for (const el of document.querySelector('main').children) {
        if (/^H[2-6]$/.test(el.tagName) && el.id) {
          part = {
            url: url + '#' + el.id,
            title: f.title,
            heading: el.textContent.trim(),
            text: ''
          }
          results.push(part)
        } else part.text += ' ' + el.textContent.replace(/\s+/g, ' ').trim()
      }
    }
    return results
  }
})
