// @vitest-environment happy-dom
/* Arena and Notebook on /mvp: the rules code owns (marking, saving, filing, proposals) and the pages' one-key rule. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import '@/funda/register'
import TabBar from '@/base/TabBar'
import ArenaScreen from './ArenaScreen'
import NotebookScreen from './NotebookScreen'
import { MOCK, ROOMS, mark, saveable, sessionOf, sprintFor } from './arena'
import { Mvp } from './edition'
import { accept, after, decline, file, notebook, resetNotebook, saveMistake, undo } from './notebook'

const mvp = (ui: ReactNode) => render(<Mvp.Provider value>{ui}</Mvp.Provider>)
const go = (hash: string) => act(() => {
  location.hash = hash
  window.dispatchEvent(new HashChangeEvent('hashchange'))
})
/* Every view spends the paper button once (design-system.md, "Emphasis"). */
const keys = (c: HTMLElement) => c.querySelectorAll('.pill.accent').length

beforeEach(() => {
  resetNotebook()
  location.hash = ''
})
afterEach(cleanup)

describe('Arena rules', () => {
  const allRight = Object.fromEntries(MOCK.map((q) => [q.id, q.right]))
  it('marks a mock by code; a blank is wrong', () => {
    expect(mark(MOCK, allRight)).toEqual({ right: 5, of: 5, wrong: [] })
    expect(mark(MOCK, { ...allRight, m2: undefined }).wrong).toEqual(['m2'])
  })
  it('offers Save only for wrong or flagged answers (NB-04)', () => {
    expect(saveable(MOCK, allRight, [])).toEqual([])
    expect(saveable(MOCK, { ...allRight, m1: 1 }, ['m4']).map((q) => q.id)).toEqual(['m1', 'm4'])
  })
  it('a weak mock opens a sprint on the first missed skill, a good one does not', () => {
    expect(sprintFor(MOCK, allRight)).toBeNull()
    expect(sprintFor(MOCK, { m4: 2, m5: 1 })).toEqual({ skill: 'Heaps', days: 4 })
  })
  it('offers what MOD-11 says first, and keeps the rest on request (MOD-12)', () => {
    expect(ROOMS.filter((r) => r.offer === 'first').map((r) => r.id)).toEqual(['tech', 'trees'])
    expect(ROOMS.some((r) => r.offer === 'ask')).toBe(true)
  })
})

describe('Notebook rules', () => {
  it('files blocks by skill in syllabus order, with no-skill blocks under Loose (NB-03)', () => {
    const { sections, loose } = file(notebook.blocks)
    expect(sections.map((s) => s.skill)).toEqual(['BST delete', 'Traversals', 'AVL rotations', 'Heaps'])
    expect(loose.map((b) => b.id)).toEqual(['b2'])
  })
  it('saving the same mock answer twice keeps one block', () => {
    expect(saveMistake(MOCK[0]!, 1)).toBe(true)
    expect(saveMistake(MOCK[0]!, 1)).toBe(false)
    expect(notebook.blocks.filter((b) => b.src === 'm1')).toHaveLength(1)
    expect(file(notebook.blocks).sections.find((s) => s.skill === 'Heaps')!.blocks.at(-1)!.right).toBe('O(n)')
  })
  it('nothing changes until Accept, and Undo puts it back (NB-05)', () => {
    const target = () => notebook.blocks.find((b) => b.id === 'b3')!
    const was = target().text
    expect(notebook.proposal.state).toBe('proposed')
    accept()
    expect(target().text).toBe(after(notebook.proposal.pieces))
    expect(notebook.versions[0]!.who).toBe('plux')
    undo()
    expect(target().text).toBe(was)
    expect(notebook.versions[0]!.n).toBe(6)
    decline()
    expect(target().text).toBe(was)
  })
  it('the student’s own edit of a proposal is saved as theirs', () => {
    accept('Rotate at the first node with balance ±2.')
    expect(notebook.blocks.find((b) => b.id === 'b3')!.by).toBe('you')
  })
})

describe('the pages', () => {
  it('/ keeps its four tabs; /mvp adds Arena and Notebook in the rail’s order', () => {
    const { container, unmount } = render(<TabBar screen="today" />)
    expect([...container.querySelectorAll('a span')].map((s) => s.textContent)).toEqual(['Today', 'Plan', 'Board', 'You'])
    unmount()
    const m = mvp(<TabBar screen="arena" />)
    expect([...m.container.querySelectorAll('a span')].map((s) => s.textContent)).toEqual(['Today', 'Plan', 'Board', 'Arena', 'Notebook', 'You'])
    expect(m.container.querySelector('a.on')?.textContent).toBe('Arena')
  })
  it('Arena home has one paper button, and it starts the scheduled mock', () => {
    go('arena')
    const { container } = mvp(<ArenaScreen />)
    expect(keys(container)).toBe(1)
    expect(container.querySelector('.pill.accent')?.getAttribute('href')).toBe('#arena/mock')
  })
  it('the mock: no Save while it runs, then Save for what went wrong', () => {
    go('arena/mock')
    const { container } = mvp(<ArenaScreen />)
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    expect(screen.queryByText('Save')).toBeNull()
    expect(screen.getByRole('button', { name: 'Flag' })).toBeTruthy()
    expect(keys(container)).toBe(1)
    for (let i = 0; i < MOCK.length - 1; i++) fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }))
    expect(screen.getAllByRole('button', { name: 'Save' })).toHaveLength(MOCK.length)
    expect(keys(container)).toBe(1)
  })
  it('an interview opens with Plux stepping out, and one key: I’m ready', () => {
    go('arena/room/tech')
    const { container } = mvp(<ArenaScreen />)
    expect(screen.getByText(/I’m your interviewer/)).toBeTruthy()
    expect(container.querySelector('.pill.accent')?.textContent).toContain('I’m ready')
    expect(keys(container)).toBe(1)
  })
  it('a role play plays its own part: the pitch room steps out as an investor', () => {
    go('arena/room/pitch')
    mvp(<ArenaScreen />)
    expect(screen.getByText(/I’m an investor/)).toBeTruthy()
    expect(sessionOf('pitch').criteria.map((c) => c.name)).toEqual(['The problem', 'Who pays', 'The moat'])
    expect(sessionOf('nope')).toBe(sessionOf('tech'))
  })
  it('Notebook shows the page filed by skill, with Plux’s proposal as its one key', () => {
    go('notebook/ds')
    const { container } = mvp(<NotebookScreen />)
    expect([...container.querySelectorAll('.an-skill')].map((h) => h.firstChild?.textContent?.trim())).toEqual(['BST delete', 'Traversals', 'AVL rotations', 'Heaps'])
    expect(keys(container)).toBe(1)
    fireEvent.click(screen.getByRole('button', { name: 'Accept' }))
    expect(screen.getByText(/Accepted. Saved as version 7/)).toBeTruthy()
  })
  it('an empty notebook says what to save and where', () => {
    go('notebook/algo')
    mvp(<NotebookScreen />)
    expect(screen.getByText('Nothing saved yet')).toBeTruthy()
  })
})
