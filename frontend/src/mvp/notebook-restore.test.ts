import { beforeEach, describe, expect, it } from 'vitest'
import { accept, notebook, resetNotebook, restore } from './notebook'

describe('version history (NB-05)', () => {
  beforeEach(resetNotebook)
  it('restoring adds a version and never deletes one', () => {
    const before = notebook.versions.length
    restore(5)
    expect(notebook.versions.length).toBe(before + 1)
    expect(notebook.versions[0]!.what).toBe('Restored v5')
  })
  it('restoring a version from before an accept brings its text back', () => {
    const b = notebook.blocks.find((x) => x.id === notebook.proposal.target)!
    const was = b.text
    accept()
    expect(b.text).not.toBe(was)
    restore(6)
    expect(b.text).toBe(was)
    expect(notebook.versions.map((v) => v.what).slice(0, 2)).toEqual(['Restored v6', notebook.proposal.title])
  })
  it('restoring the current version does nothing', () => {
    const before = notebook.versions.length
    restore(notebook.versions[0]!.n)
    expect(notebook.versions.length).toBe(before)
  })
})
