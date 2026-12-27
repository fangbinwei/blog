import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'

// PropellerStudy addresses its images in source pixels. A homepage atlas
// or a missing alpha channel would make both versions of the experiment wrong.
for (const phase of ['day', 'night']) {
  test(
    phase + ' close-up has a separate sky, transparent hull and 96 transparent blade frames',
    async () => {
      for (const [part, width, height] of [
        ['sky', 1956, 1290],
        ['hull', 1956, 1290],
        ['prop', 12 * 288, 8 * 468]
      ]) {
        const path = new URL(`../content/public/notes/air/${phase}-${part}.webp`, import.meta.url)
        const data = await readFile(path)
        assert.equal(data.toString('ascii', 8, 12), 'WEBP', part)
        if (part === 'sky') {
          assert.equal(data.toString('ascii', 12, 16), 'VP8 ')
          assert.equal(data.readUInt16LE(26), width)
          assert.equal(data.readUInt16LE(28), height)
        } else {
          assert.equal(data.toString('ascii', 12, 16), 'VP8X', part)
          assert.ok(data[20] & 0x10, part + ' needs transparency')
          assert.equal(data.readUIntLE(24, 3) + 1, width, part)
          assert.equal(data.readUIntLE(27, 3) + 1, height, part)
        }
      }
    }
  )
}
