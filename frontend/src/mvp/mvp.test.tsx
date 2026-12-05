// @vitest-environment happy-dom
/* /mvp: the change log's rules, and each screen showing what the MVP adds while `/` stays as it was. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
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
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('backend off')))
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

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
  it('Today opens on one question, then the step alone with one number and “Also waiting” (LOOP-28, NAV-07)', () => {
    sessionStorage.clear()
    location.hash = 'today'
    const first = mvp(<HomeScreen />)
    // LOOP-28: the first screen is one loaded question with "Not now", and no score.
    expect(screen.getByText(/one question to start/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
    // NAV-07: the step, one number with the weekly ring, and one line of counts. No peek tiles, no change cards.
    expect(screen.queryByText('Start an OS sprint on Monday')).toBeNull()
    expect(screen.getByText(/proofs? this week/)).toBeTruthy()
    expect(screen.getByText('Also waiting')).toBeTruthy()
    expect(screen.getByRole('link', { name: /changes?$/ })).toBeTruthy()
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
  it('Plan reads near to far, with History apart, and a forecast', async () => {
    mvp(<MapScreen />)
    expect(screen.getByRole('img', { name: /Likely \d+ to \d+% by/ })).toBeTruthy()
    // The trail is Plan's first view (product lead, 2026-11-30); the card grid is its second tab.
    expect(screen.getAllByRole('radio').map((t) => t.textContent)).toEqual(expect.arrayContaining(['Trail', 'Cards', 'Today', 'This week', 'Degree']))
    expect(await screen.findByText('You are here')).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: 'Cards' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Which courses feed these?' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Open the Data Structures skills' }))
    expect(await screen.findByRole('navigation', { name: 'Where you are' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /History/ }))
    expect(await screen.findByText('Your first plan', {}, { timeout: 3000 })).toBeTruthy()
  })
  it('History decides a waiting change in its row (review P7)', async () => {
    mvp(<MapScreen />)
    fireEvent.click(screen.getByRole('button', { name: /History/ }))
    const row = await screen.findByRole('group', { name: /^Decide: / }, { timeout: 3000 })
    const id = log.changes.find((c) => c.state === 'proposed' && row.getAttribute('aria-label') === `Decide: ${c.title}`)!.id
    fireEvent.click(screen.getAllByRole('button', { name: /Approve/ })[0]!)
    expect(find(id)!.state).toBe('approved')
  })
  it('You shows what Plux thinks you know, the reads, what it keeps and settings (YOU-10, R-033, KNW-33, R-046)', () => {
    mvp(<YouScreen />)
    // One question per view: what Plux thinks you know comes first, each card with its reason and a dispute.
    expect(screen.getAllByRole('button', { name: /That’s wrong|60 seconds to prove it/ }).length).toBeGreaterThan(0)
    const rec = screen.getByText('Recursion', { selector: '.fa-bel b' }).closest('li')!
    fireEvent.click(rec.querySelector('button')!)
    expect(screen.getByRole('dialog')).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: 'Your proof' }))
    expect(screen.getByText('Sure and right')).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: 'What I keep' }))
    expect(screen.getAllByText('You told me on 3 Nov', { exact: false }).length).toBeGreaterThan(0)
    fireEvent.click(screen.getByRole('radio', { name: 'Settings' }))
    expect(screen.getByRole('radio', { name: /Balanced/ }).getAttribute('aria-checked')).toBe('true')
    expect(screen.queryByLabelText('Model')).toBeNull()
  })
  it('the Board still renders', () => {
    mvp(<LearnBoard />)
    expect((screen.queryByText('I teach out loud') ?? screen.queryByText('I talk to you')) ?? screen.queryByText('What are we working out?')).toBeTruthy()
  })
  it('the Fork compares journeys and turns a choice into a change', () => {
    mvp(<ForkScreen />)
    expect(screen.getByText('Proof')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /Lead with one/ }))
    expect(screen.getByText('Done. It’s on Home as a change you can undo.')).toBeTruthy()
    expect(openChanges()[0]!.source).toMatch(/checkpoint/)
  })
  it('Admin previews impact and the time machine adds a change card', () => {
    location.hash = '#admin/catalogue'
    mvp(<AdminScreen />)
    fireEvent.click(screen.getAllByRole('button', { name: /Edit/ })[0]!)
    // CS201 teaches Riya's Data Structures cards and nothing on the founder plan: a real count, not a made-up one.
    expect(screen.getByText('1 of 2 sample plans use CS201.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(screen.getByText(/1 of 2 sample plans use CS201; checked: Sem \d+ is at \d+ of 24 credits/)).toBeTruthy()
    act(() => {
      location.hash = '#admin'
      window.dispatchEvent(new HashChangeEvent('hashchange'))
    })
    const before = log.changes.length
    fireEvent.click(screen.getByRole('button', { name: /A weak quiz/ }))
    expect(log.changes.length).toBe(before + 1)
  })
  it('Admin shows backend flags with a Clear button, and says so when the backend is off', async () => {
    location.hash = '#admin'
    const flag = { student_id: 's01', question_id: 'q-bst-3', reason: 'wrong answer', note: null, status: 'held', created_at: '2026-12-04' }
    vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve(url === '/api/admin/flags' ? Response.json({ flags: [flag], held: 1 }) : new Response('', { status: 503 }))))
    mvp(<AdminScreen />)
    expect(await screen.findByText('q-bst-3')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Clear' })).toBeTruthy()
    expect(await screen.findByText('Sample data, backend off')).toBeTruthy()
  })
})
