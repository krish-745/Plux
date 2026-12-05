// @vitest-environment happy-dom
/* The Ask cards (C24, C25): a live proposal's card changes only after the route says yes, and shows the refusal otherwise. */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Waiting } from './Rows'
import { today } from './state'
import type { LiveToday } from './api'

const LIVE = {
  proposalsLive: true, nudges: [], goals: { GOAL_AI: 'AI engineer' },
  proposals: [{ id: 41, kind: 'set_hours', payload: { hours_per_week: 8 }, reason: 'You asked for more.' }, { id: 42, kind: 'change_goal', payload: { goal_id: 'GOAL_AI' } }],
} as unknown as LiveToday

function serve(routes: Record<string, [number, unknown]>) {
  const calls: { url: string; body?: unknown }[] = []
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ url, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    const hit = Object.entries(routes).find(([k]) => url.includes(k))
    const [status, body] = hit ? hit[1] : [404, { detail: 'not here' }]
    return new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })
  }))
  return calls
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); today.live = null; today.changes = {} })

describe('Plux asks, live', () => {
  it('shows every live proposal with the goal name', () => {
    today.live = LIVE
    render(<Waiting />)
    expect(screen.getByText('Plan 8 hours a week?')).toBeTruthy()
    expect(screen.getByText('Change your goal to AI engineer?')).toBeTruthy()
  })

  it('stays unchanged after a 404 and says why', async () => {
    today.live = LIVE
    serve({ '/proposals/41/approve': [404, { detail: 'no such proposal' }] })
    render(<Waiting />)
    fireEvent.click(screen.getAllByRole('button', { name: 'Yes, add it' })[0]!)
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('no such proposal'))
    expect(screen.getByText('Plan 8 hours a week?')).toBeTruthy()
    expect(today.changes['live-41']).toBeUndefined()
  })

  it('flips after a 2xx applied', async () => {
    today.live = LIVE
    serve({ '/proposals/41/approve': [200, { status: 'applied', id: 41 }] })
    render(<Waiting />)
    fireEvent.click(screen.getAllByRole('button', { name: 'Yes, add it' })[0]!)
    await waitFor(() => expect(today.changes['live-41']).toBe('approved'))
  })

  it('declines with the picked reason', async () => {
    today.live = LIVE
    const calls = serve({ '/proposals/42/decline': [200, { status: 'declined', id: 42 }] })
    render(<Waiting />)
    fireEvent.click(screen.getAllByRole('button', { name: 'No' })[1]!)
    fireEvent.click(screen.getByRole('button', { name: 'Not my goal right now' }))
    await waitFor(() => expect(today.changes['live-42']).toBe('declined'))
    expect(calls.find((c) => c.url.includes('/decline'))?.body).toEqual({ reason: 'not_my_goal' })
  })

  it('shows no sample ask when the route answered with none', () => {
    today.live = { ...LIVE, proposals: [] } as unknown as LiveToday
    render(<Waiting />)
    expect(screen.queryByText(/Plux asks/)).toBeNull()
  })
})
