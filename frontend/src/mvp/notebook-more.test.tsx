// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { activeSkills } from '@/base/journey'
import { buildDeck, answer } from './deck'
import { evidence } from './evidence'
import { log } from './log'
import { LiveScene, NotesDraft } from './NotebookMore'
import NotebookScreen from './NotebookScreen'
import { acceptNotes, declineNotes, draftNotes, makeNotes, mistakeFor, notebook, notes, resetNotebook, saveDeckMistake, saveLine, saveScene } from './notebook'

afterEach(() => {
  cleanup()
  resetNotebook()
})

describe('Notebook saves (R-178, R-179)', () => {
  it('a Board line files under its skill, and saving it twice keeps one block', () => {
    expect(saveLine('board-rule', 'Smaller goes left.', 'BST insert')).toBe(true)
    expect(saveLine('board-rule', 'Smaller goes left.', 'BST insert')).toBe(false)
    expect(notebook.blocks.filter((b) => b.src === 'board-rule')).toHaveLength(1)
  })
  it('a saved scene keeps its card id and draws again with its check working, as practice', () => {
    saveScene('sql', 'What comes back?', 'SQL')
    expect(notebook.blocks.at(-1)!.card).toBe('sql')
    const before = evidence.list.length
    render(<LiveScene card="sql" />)
    const chip = document.querySelector<HTMLButtonElement>('.nb-live .chip, .nb-live .sb-tap')
    expect(document.querySelector('.nb-live svg')).toBeTruthy()
    if (chip) fireEvent.click(chip)
    expect(evidence.list.length).toBe(before)
  })
  it('names a saved lesson and replays its drawing rather than the sample tree', () => {
    saveScene('problem', 'Which line is the problem?', 'Framing a problem')
    render(<NotebookScreen />)
    const block = screen.getByText('Which line is the problem?').closest('li')!
    expect(block.querySelector('svg[aria-label="A binary search tree, 8 at the root"]')).toBeNull()
    fireEvent.click(block.nextElementSibling!.querySelector('button')!)
    expect(screen.getByRole('img', { name: 'Source quote: Which line is the problem?' })).toBeTruthy()
  })
  it('a scene with no stock lesson says so instead of drawing nothing', () => {
    render(<LiveScene card="gone" />)
    expect(screen.getByText(/isn’t on this device/)).toBeTruthy()
  })
})

describe('Saved mistakes come back (R-183, R-185)', () => {
  it('a missed recall, saved, leads its card next time, then a fresh one; retrying it logs no evidence', () => {
    const deck = buildDeck(0)
    const card = deck.find((c) => c.kind === 'recall' && c.q)!
    saveDeckMistake(card.skill!, card.title, card.q!, (card.q!.right + 1) % card.q!.options.length)
    expect(mistakeFor(card.skill!)).toBeTruthy()
    const again = buildDeck(1)
    const i = again.findIndex((c) => c.id === `mistake-${card.skill}`)
    expect(i).toBeGreaterThanOrEqual(0)
    expect(again[i]!.retry).toBe(true)
    const before = evidence.list.length
    const proof = activeSkills().find((s) => s.id === card.skill)!.proof
    expect(answer(again[i]!, again[i]!.q!.right, true)).toBe(true)
    expect(evidence.list.length).toBe(before)
    expect(activeSkills().find((s) => s.id === card.skill)!.proof).toBe(proof)
    log.today = 0
  })
})

describe('Make me notes (R-186)', () => {
  it('drafts weak skills first, every line cited, and a skill with no notes stays with none', () => {
    const d = draftNotes()
    const firstProven = d.findIndex((p) => p.mastery === 'proven')
    expect(d.slice(0, firstProven).every((p) => p.mastery !== 'proven')).toBe(true)
    expect(d.slice(firstProven).every((p) => p.mastery === 'proven')).toBe(true)
    expect(d.flatMap((p) => p.lines).every((l) => l.cite.startsWith('cn-'))).toBe(true)
    expect(d.find((p) => p.skill === 'Hashing')!.lines).toHaveLength(0)
  })
  it('Decline leaves nothing behind; Accept files each line once, as one version', () => {
    const blocks = notebook.blocks.length
    const versions = notebook.versions.length
    makeNotes('Notes for unit 3')
    declineNotes()
    expect(notebook.blocks.length).toBe(blocks)
    expect(notes.draft).toBeNull()
    makeNotes('Notes for unit 3')
    const n = acceptNotes()
    expect(n).toBeGreaterThan(0)
    expect(notebook.blocks.length).toBe(blocks + n)
    expect(notebook.versions.length).toBe(versions + 1)
    makeNotes('Notes for unit 3')
    expect(acceptNotes()).toBe(0)
  })
  it('the draft shows the no-notes line and files on Accept', () => {
    makeNotes('Notes for unit 3')
    render(<NotesDraft />)
    expect(screen.getByText(/No class notes on Hashing yet/)).toBeTruthy()
    fireEvent.click(screen.getByText('Accept and file'))
    expect(notes.draft).toBeNull()
  })
})
