// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import NotebookScreen from './NotebookScreen'
import { accept, capture, notebook, resetNotebook, restore } from './notebook'

describe('Notebook version history', () => {
  beforeEach(resetNotebook)
  afterEach(cleanup)

  it('restores a row and keeps both versions and independent saves', () => {
    const summary = notebook.blocks.find((block) => block.id === notebook.proposal.target)!
    const original = summary.text
    accept('Rotate at the first unbalanced node.')
    const ownNote = capture('Review AVL before the tutorial.')
    location.hash = 'notebook/ds/history'
    render(<NotebookScreen />)
    const earlier = screen.getByText('Saved a heap fact from Lecture 15').closest('li')!
    fireEvent.click(within(earlier).getByRole('button', { name: 'Restore' }))
    expect(summary.text).toBe(original)
    expect(notebook.versions.slice(0, 2).map((version) => version.n)).toEqual([8, 7])
    restore(7)
    expect(summary.text).toBe('Rotate at the first unbalanced node.')
    expect(summary.by).toBe('you')
    expect(notebook.blocks.some((block) => block.id === ownNote.id)).toBe(true)
  })

  it('ignores unknown and current versions', () => {
    restore(999)
    restore(6)
    expect(notebook.versions.map((version) => version.n)).toEqual([6, 5, 4])
  })
})
