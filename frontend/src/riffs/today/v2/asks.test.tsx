// @vitest-environment happy-dom
/* The Ask cards (C24, C25): a live proposal's card changes only after the route says yes, and shows the refusal otherwise. */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Waiting } from './Rows'
import { act, stepOf, today } from './state'
import { pickMinutes, pickWhy, reloadToday } from './live'
import type { LiveToday } from './api'

const LIVE = {
  proposalsLive: true, nudges: [], goals: { GOAL_AI: 'AI engineer' },
  proposals: [{ id: 41, kind: 'set_hours', payload: { hours_per_week: 8 }, reason: 'You asked for more.' }, { id: 42, kind: 'change_goal', payload: { goal_id: 'GOAL_AI' } }],
} as unknown as LiveToday

/** Stubs fetch by path (query dropped, matched on the end; the first key that matches wins, so list longer keys first). A route may be a function, to answer differently per call. */
type Route = [number, unknown] | (() => [number, unknown])
function serve(routes: Record<string, Route>) {
  const calls: { url: string; body?: unknown }[] = []
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ url, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    const path = url.split('?')[0]!
    const found = Object.entries(routes).find(([k]) => path.endsWith(k))
    const hit = found && [found[0], typeof found[1] === 'function' ? found[1]() : found[1]] as const
    const [status, body] = hit ? hit[1] : [404, { detail: 'not here' }]
    return new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })
  }))
  return calls
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); today.live = null; today.changes = {} })

describe('live loads (live.ts)', () => {
  /** /today answers with a step whose minutes are the minutes asked; `slow` holds the first answer back. */
  function stubToday(proposals: () => unknown[], slow?: Promise<void>) {
    let first = true
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      const path = url.split('?')[0]!
      const min = Number(new URL(url, 'http://x').searchParams.get('minutes') ?? 0)
      if (path.endsWith('/proposals') && first && slow) { first = false; const body = proposals(); await slow; return new Response(JSON.stringify(body)) }
      const body = path.endsWith('/today') ? { step: { topic_name: `Block for ${min}`, minutes: min } }
        : path.endsWith('/proposals') ? proposals() : path.endsWith('/nudges') ? [] : {}
      return new Response(JSON.stringify(body))
    }))
  }

  it('drops an older reload that lands after a newer one', async () => {
    let release!: () => void
    const slow = new Promise<void>((r) => (release = r))
    let n = 0
    stubToday(() => [{ id: ++n }], slow)
    const older = reloadToday()
    const newer = reloadToday()
    await newer
    release(); await older
    expect(today.live?.proposals.map((p) => p.id)).toEqual([2])
  })

  it('a minutes pick before the first load lands is applied when it lands', async () => {
    stubToday(() => [])
    act.scenario('normal')
    const load = reloadToday({ first: true })
    pickMinutes(30)
    await load
    await waitFor(() => expect(stepOf(today).title).toBe('Block for 30'))
  })

  it('caps the live step at 5 minutes after "Too hard"', async () => {
    stubToday(() => [])
    act.scenario('normal')
    await reloadToday({ first: true })
    pickWhy('Too hard')
    await waitFor(() => expect(stepOf(today).title).toBe('Block for 5'))
    expect(stepOf(today).min).toBe(5)
    today.live!.data.step = { id: 'live-x', title: 'Long', why: '', rule: '', min: 40 }
    expect(stepOf(today).min).toBe(5)
  })
})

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

  /** The routes loadToday reads; `proposals` is what the reload sees after the write. */
  const reload = (proposals: Route): Record<string, Route> => ({
    '/today': [200, { step: null, exam_week: true }], '/nudges': [200, []], '/proposals': proposals,
    '/onboarding/options': [200, { goals: [{ id: 'GOAL_AI', name: 'AI engineer' }] }], '/options': [200, {}],
    '/rewards': [200, { streak: { this_week: { proof_days: 1, target: 4 } } }],
  })

  it('flips after a 2xx applied, and the reload shows what is still open', async () => {
    today.live = LIVE
    serve({ '/proposals/41/approve': [200, { status: 'applied', id: 41 }], ...reload([200, [LIVE.proposals[1]]]) })
    render(<Waiting />)
    fireEvent.click(screen.getAllByRole('button', { name: 'Yes, add it' })[0]!)
    await waitFor(() => expect(today.live?.rewards).toBeTruthy())
    expect(today.changes['live-41']).toBe('approved')
    expect(screen.queryByText('Plan 8 hours a week?')).toBeNull()
    expect(screen.getByText('Change your goal to AI engineer?')).toBeTruthy()
    expect(screen.getAllByText(/Plux asks/)).toHaveLength(1)
  })

  it('a reload whose proposals GET fails keeps the live cards, never the sample ask', async () => {
    today.live = LIVE
    const calls = serve({ '/proposals/41/approve': [200, { status: 'applied', id: 41 }], ...reload([500, { detail: 'down' }]) })
    render(<Waiting />)
    fireEvent.click(screen.getAllByRole('button', { name: 'Yes, add it' })[0]!)
    await waitFor(() => expect(calls.some((c) => c.url.includes('/rewards'))).toBe(true))
    await new Promise((r) => setTimeout(r, 0))
    expect(today.live?.proposals.map((p) => p.id)).toEqual([41, 42])
    expect(today.live?.rewards).toBeUndefined()
    expect(screen.queryByText(/timed-sets block/)).toBeNull()
    expect(screen.getByText('Plan 8 hours a week: added.')).toBeTruthy()
    expect(screen.getByText('Change your goal to AI engineer?')).toBeTruthy()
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
