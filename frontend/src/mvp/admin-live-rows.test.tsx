// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { LiveRowStats, LiveTimeMachine } from './AdminLive'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const table = (el: React.ReactNode) => render(<table><tbody><tr>{el}</tr></tbody></table>)

describe('live student row', () => {
  it('loads readiness and plan changes on a tap', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve(url.includes('/lab/readiness') ? Response.json({ proven_share: 0.5, has_topic_map: true }) : Response.json({ counts: { changes: 2 } }))))
    table(<LiveRowStats id="U1" auto={false} />)
    fireEvent.click(screen.getByRole('button', { name: 'Load' }))
    expect(await screen.findByText('50%')).toBeTruthy()
    expect(screen.getByText('2')).toBeTruthy()
  })
  it('shows the error when the backend refuses, not a dash', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response(JSON.stringify({ detail: 'unknown student U1' }), { status: 404 }))))
    table(<LiveRowStats id="U1" auto />)
    expect((await screen.findByRole('alert')).textContent).toBe('The backend answered 404: unknown student U1')
  })
})

describe('live time machine', () => {
  it('a failed poll says so and polls again, so the run doesn’t stick at running', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    let polls = 0
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith('/personas')) return Promise.resolve(Response.json({ personas: [{ id: 'steady', name: 'Steady', plain: '' }] }))
      if (url.endsWith('/time/scenarios') && init?.method === 'POST') return Promise.resolve(Response.json({ id: 'sc1', state: 'running', day: 0, days: 2, line: 'Started.' }))
      if (url.endsWith('/time/scenarios')) return Promise.resolve(Response.json({ line: '', scenarios: [] }))
      polls += 1
      return Promise.resolve(polls === 1 ? new Response(JSON.stringify({ detail: 'busy' }), { status: 500 }) : Response.json({ id: 'sc1', state: 'done', day: 2, days: 2, line: 'Done. Simulated.' }))
    }))
    render(<LiveTimeMachine sid="U1" />)
    fireEvent.click(await screen.findByRole('button', { name: /Run 14 days/ }))
    expect(await screen.findByText('Started.')).toBeTruthy()
    await vi.advanceTimersByTimeAsync(1600)
    expect((await screen.findByRole('alert')).textContent).toMatch(/Couldn’t check the run, trying again. The backend answered 500: busy/)
    await vi.advanceTimersByTimeAsync(5100)
    expect(await screen.findByText('Done. Simulated.')).toBeTruthy()
    expect(screen.queryByRole('alert')).toBeNull()
    vi.useRealTimers()
  })
  it('a new student starts clean (keyed by sid)', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => Promise.resolve(
      url.endsWith('/personas') ? Response.json({ personas: [] }) : init?.method === 'POST' ? Response.json({ id: 'sc1', state: 'done', day: 2, days: 2, line: 'Run for U1.' }) : Response.json({ line: '', scenarios: [] }))))
    const { rerender } = render(<LiveTimeMachine key="U1" sid="U1" />)
    fireEvent.click(await screen.findByRole('button', { name: /Run 14 days/ }))
    expect(await screen.findByText('Run for U1.')).toBeTruthy()
    rerender(<LiveTimeMachine key="U2" sid="U2" />)
    expect(screen.queryByText('Run for U1.')).toBeNull()
    expect(screen.getByText(/for U2/)).toBeTruthy()
  })
})
