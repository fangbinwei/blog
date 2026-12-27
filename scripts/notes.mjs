import { readFile, writeFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

// Only consume a deliberately selected, already public Inkpress site.json.
// Never copy the vault, publication diagnostics, page bodies or private accounts.
export function publicNotes(index, base) {
  const root = new URL(base)
  if (
    root.protocol !== 'https:' ||
    root.username ||
    root.password ||
    root.search ||
    root.hash ||
    !root.pathname.endsWith('/')
  )
    throw Error('Expected a public HTTPS site root ending in /')
  if (!Array.isArray(index.pages) || !index.navTree) throw Error('Invalid Inkpress public index')
  return index.pages.map((p) => {
    if (typeof p.path !== 'string' || !p.title?.trim() || !Array.isArray(p.headings))
      throw Error('Invalid page')
    const link = new URL(p.path, root)
    if (
      link.origin !== root.origin ||
      !link.pathname.startsWith(root.pathname) ||
      link.username ||
      link.password ||
      link.search ||
      link.hash ||
      !link.pathname.endsWith('.html')
    )
      throw Error('Unexpected note URL: ' + p.path)
    return { title: p.title, url: link.href, text: p.headings.map((h) => h.text).join(' ') }
  })
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [file, site] = process.argv.slice(2)
  if (!file || !site)
    throw Error('Usage: node scripts/notes.mjs path/to/public/site.json https://notes.example.org/')
  const notes = publicNotes(JSON.parse(await readFile(file, 'utf8')), site)
  await writeFile(
    new URL('../.vitepress/notes.json', import.meta.url),
    JSON.stringify(notes, null, 2) + '\n'
  )
  console.log(
    'Imported ' +
      notes.length +
      ' public note references. Review .vitepress/notes.json before publication.'
  )
}
