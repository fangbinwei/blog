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
        interactive: f.interactive === true
      }
    })
    .sort((a, b) => b.date.localeCompare(a.date) || a.url.localeCompare(b.url))
}
