// @vitest-environment happy-dom
/* /mvp: the change log's rules, and each screen showing what the MVP adds while `/` stays as it was. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import '@/funda/register'
import HomeScreen from '@/base/HomeScreen'
import LearnBoard from '@/base/LearnBoard'
import MapScreen from '@/base/MapScreen'
import YouScreen from '@/base/YouScreen'
import { journey } from '@/base/journey'
import AdminScreen from './AdminScreen'
import ForkScreen from './ForkScreen'
import { Mvp } from './edition'
import { approve, decline, find, history, isOn, log, openChanges, redo, resetAll, undo } from './log'

const mvp = (ui: ReactNode) => render(<Mvp.Provider value>{ui}</Mvp.Provider>)

beforeEach(() => {
  resetAll()
  journey.personaId = 'sde'
})
afterEach(cleanup)

describe('the change log', () => {
  it('Home gets at most three open changes, newest first', () => {
    const open = openChanges()
    expect(open.length).toBeLessThanOrEqual(3)
    expect(open.every((c) => c.state === 'applied' || c.state === 'proposed')).toBe(true)
  })
  it('undo and redo flip a change, and history keeps it', () => {
    undo('db-move')
    expect(isOn('db-move')).toBe(false)
    expect(openChanges().some((c) => c.id === 'db-move')).toBe(false)
    expect(history().some((c) => c.id === 'db-move' && c.state === 'undone')).toBe(true)
    redo('db-move')
    expect(isOn('db-move')).toBe(true)
  })
  it('“Not this” records the reason and proposes the alternative', () => {
    const alt = decline('os-sprint', 'Not enough time')
    expect(find('os-sprint')!.reason).toBe('Not enough time')
    expect(log.corrections.length).toBe(1)
    expect(alt?.state).toBe('proposed')
    expect(openChanges().some((c) => c.id === alt!.id)).toBe(true)
  })
  it('approve takes a proposal off Home', () => {
    approve('os-sprint')
    expect(find('os-sprint')!.state).toBe('approved')
    expect(openChanges().some((c) => c.id === 'os-sprint')).toBe(false)
  })
  it('only shows the selected student’s changes', () => {
    journey.personaId = 'pm'
    expect(history().every((c) => c.persona === 'pm')).toBe(true)
  })
})

describe('/mvp screens', () => {
  it('Today’s first screen is the step alone; the rest are one tap away', () => {
    location.hash = 'today'
    const first = mvp(<HomeScreen />)
    // Review H1: three peek tiles, each showing its one item. The change waiting on you is decided in place.
    expect(screen.queryByText('I moved Databases up to Sem 5')).toBeNull()
    expect(screen.getByText('Start an OS sprint on Monday')).toBeTruthy()
    expect(screen.getByRole('link', { name: '2 more changes' })).toBeTruthy()
    expect(screen.getByText('Watch MIT 6.006, lecture 5')).toBeTruthy()
    expect(screen.getByText(/Backend engineer, \d+%/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /Approve/ }))
    expect(screen.queryByText('Start an OS sprint on Monday')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Something else' }))
    expect(screen.getByText('Keep your Recursion card')).toBeTruthy()
    first.unmount()
  })
  it('Today’s subpages hold the changes, what’s coming and the cards', () => {
    location.hash = 'today/changes'
    const a = mvp(<HomeScreen />)
    expect(screen.getByText('I moved Databases up to Sem 5')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Approve/ })).toBeTruthy()
    a.unmount()
    location.hash = 'today/coming'
    const b = mvp(<HomeScreen />)
    expect(screen.getByRole('checkbox', { name: /MIT 6.006/ })).toBeTruthy()
    expect(screen.getByText(/^Checkpoint in \d+ days/)).toBeTruthy()
    b.unmount()
    location.hash = ''
  })
  it('Home on / has none of it', () => {
    render(<HomeScreen />)
    expect(screen.queryByText('I moved Databases up to Sem 5')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Something else' })).toBeNull()
  })
  it('Plan opens on Journey, reads near to far, then History, and a forecast', async () => {
    mvp(<MapScreen />)
    expect(screen.getByText(/^Likely \d+–\d+% by .+ at 6 hours a week\.$/)).toBeTruthy()
    // The override: no Today tab in Plan (Home owns today), and Plan opens on Journey.
    expect(screen.getAllByRole('tab').map((t) => t.textContent)).toEqual(['Week', 'Journey', 'Degree', 'History'])
    expect(screen.getByRole('tab', { name: 'Journey' }).getAttribute('aria-selected')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Which courses teach these?' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Open the Data Structures skills' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Degree' }))
    expect(await screen.findByRole('button', { name: 'Open the Data Structures skills' })).toBeTruthy()
    fireEvent.click(screen.getByRole('tab', { name: 'History' }))
    expect(await screen.findByText('Your first plan', {}, { timeout: 3000 })).toBeTruthy()
  })
  it('History decides a waiting change in its row (review P7)', async () => {
    mvp(<MapScreen />)
    fireEvent.click(screen.getByRole('tab', { name: 'History' }))
    const row = await screen.findByRole('group', { name: /^Decide: / }, { timeout: 3000 })
    const id = log.changes.find((c) => c.state === 'proposed' && row.getAttribute('aria-label') === `Decide: ${c.title}`)!.id
    fireEvent.click(screen.getAllByRole('button', { name: /Approve/ })[0]!)
    expect(find(id)!.state).toBe('approved')
  })
  it('You shows sources, observations and contest', () => {
    mvp(<YouScreen />)
    expect(screen.getByText('You said, 3 Nov', { exact: false })).toBeTruthy()
    // One question per view: proof and observations sit on their own tabs.
    expect(screen.queryByRole('button', { name: 'This is wrong' })).toBeNull()
    fireEvent.click(screen.getByRole('tab', { name: 'What I’ve noticed' }))
    expect(screen.getAllByText('What I’ve noticed').length).toBeGreaterThan(1)
    fireEvent.click(screen.getByRole('tab', { name: 'Your proof' }))
    expect(screen.getAllByRole('button', { name: 'This is wrong' }).length).toBeGreaterThan(0)
    fireEvent.click(screen.getAllByRole('button', { name: 'I know this' })[0]!)
    expect(screen.getByRole('dialog')).toBeTruthy()
  })
  it('a belief can be removed and brought back with Undo (review Y2)', () => {
    mvp(<YouScreen />)
    fireEvent.click(screen.getByRole('button', { name: 'Remove Best time' }))
    // The row is leaving (its exit transition keeps it in the DOM a moment); its place now offers Undo.
    expect(screen.getByRole('status').textContent).toMatch(/Removed Best time/)
    fireEvent.click(screen.getByRole('button', { name: /Undo/ }))
    expect(screen.getAllByRole('button', { name: 'Edit Best time' }).length).toBeGreaterThan(0)
    expect(screen.getAllByText('After class, around 20 minutes').length).toBeGreaterThan(0)
  })
  it('the Board still renders', () => {
    mvp(<LearnBoard />)
    expect(screen.queryByText('I talk to you') ?? screen.queryByText('What are we working out?')).toBeTruthy()
  })
  it('the Fork compares journeys and turns a choice into a change', () => {
    mvp(<ForkScreen />)
    expect(screen.getByText('Proof')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /Lead with one/ }))
    expect(screen.getByText('Done. It’s on Home as a change you can undo.')).toBeTruthy()
    expect(openChanges()[0]!.source).toMatch(/checkpoint/)
  })
  it('Admin previews impact and the time machine adds a change card', () => {
    mvp(<AdminScreen />)
    fireEvent.click(screen.getAllByRole('button', { name: /Edit/ })[0]!)
    // CS201 teaches Riya's Data Structures cards and nothing on the founder plan: a real count, not a made-up one.
    expect(screen.getByText('1 of 2 sample plans use CS201.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(screen.getByText(/1 of 2 sample plans use CS201; checked: Sem \d+ is at \d+ of 24 credits/)).toBeTruthy()
    const before = log.changes.length
    fireEvent.click(screen.getByRole('button', { name: /A weak quiz/ }))
    expect(log.changes.length).toBe(before + 1)
  })
})
