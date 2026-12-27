import { parseHTML } from 'linkedom'

// HTML parsers can treat a self-closing Vue component as an open element
// containing all subsequent headings. Walk wrappers, keeping each block once.
const heading = 'h2[id],h3[id],h4[id],h5[id],h6[id]'
function* blocks(parent) {
  for (const node of parent.childNodes) {
    if (node.nodeType === 1 && node.querySelector(heading)) yield* blocks(node)
    else if (node.nodeType === 1 || node.nodeType === 3) yield node
  }
}

export function searchSections(html, url, { title, description, category, author }) {
  const { document } = parseHTML('<main>' + html + '</main>')
  for (const node of document.querySelectorAll(
    'script,style,.line-numbers-wrapper,.header-anchor,.copy,.byline'
  ))
    node.remove()

  let part = {
    url,
    title,
    author,
    text: [description, category, author].filter(Boolean).join('\n')
  }
  const sections = [part]
  for (const el of blocks(document.querySelector('main'))) {
    const text = el.textContent.replace(/\s+/g, ' ').trim()
    if (el.nodeType === 1 && el.matches(heading)) {
      part = { url: url + '#' + el.id, title, author, heading: text, text: '' }
      sections.push(part)
    } else if (text) part.text += (part.text ? '\n' : '') + text
  }
  return sections
}
