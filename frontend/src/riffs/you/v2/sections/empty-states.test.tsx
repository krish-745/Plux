// @vitest-environment happy-dom
/* Empty data shows the design system's EmptyState, never a blank or a hand-rolled line (product lead, 6 Dec). */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CheatSheet, NotebookEmpty, VersionHistory } from '@/base/ds/Notebook'
import { Roster } from '@/riffs/arena/v2/Roster'
import { PastResults } from '@/base/ds/Arena'
import { SECTIONS } from '.'
import { record, reset } from '../record'

afterEach(cleanup)
beforeEach(() => reset())
vi.spyOn(console, 'warn').mockImplementation(() => {})

describe('Notebook empties', () => {
  it('a failed load says so and offers Try again', () => {
    const retry = vi.fn()
    const { container } = render(<NotebookEmpty state="failed" reason="Your notebook didn’t load" onRetry={retry} />)
    expect(container.querySelector('.es-offline')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(retry).toHaveBeenCalled()
  })
  it('a Find with no hits names the query and offers Clear', () => {
    const clear = vi.fn()
    const { container } = render(<NotebookEmpty state="nomatch" query="heap" book="DS and Algorithms" onClear={clear} />)
    expect(container.querySelector('.es-search')).toBeTruthy()
    expect(screen.getByText(/Nothing matched “heap”/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
    expect(clear).toHaveBeenCalled()
  })
  it('a book with no versions says what makes one', () => {
    const { container } = render(<VersionHistory versions={[]} />)
    expect(container.querySelector('.es-inline')).toBeTruthy()
    expect(container.querySelector('.an-history')).toBeNull()
  })
  it('a one-page sheet with nothing weak says so', () => {
    const { container } = render(<CheatSheet course="DS" exam="Mid-sem" sections={[]} misses={[]} />)
    expect(container.querySelector('.es-clear')).toBeTruthy()
  })
})

describe('other empties', () => {
  it('an empty roster says to pick a goal', () => {
    const { container } = render(<Roster groups={[]} sel="" onPick={() => {}} axes={() => []} />)
    expect(container.querySelector('.es-deck')).toBeTruthy()
  })
  it('no past results is the results scene', () => {
    const { container } = render(<PastResults results={[]} />)
    expect(container.querySelector('.es-results')).toBeTruthy()
  })
  it('You keeps nothing: the tray scene, not a bare line', () => {
    record.kept = []
    const Keeps = SECTIONS.find((s) => s.id === 'keeps')!.Body
    const { container } = render(<Keeps />)
    expect(container.querySelector('.es-tray')).toBeTruthy()
    expect(container.querySelector('.yr-empty')).toBeNull()
  })
})
