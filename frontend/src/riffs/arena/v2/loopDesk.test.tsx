// @vitest-environment happy-dom
/* The /riffs/arena/v2 practice desk on the core loop (the same useLoopDesk the /mvp desk uses): the plan room asks one
   question at a time, a typed number is posted as typed, "Show me" is a give-up, and the sitting is recorded from the
   attempts. A 409 from the loop desk (P1_PRACTISE=blocks) plays the fixed desk, which arenaLive.test.tsx covers. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import PracticeRoom from './Practice'
import { ROOMS } from './data'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })
type Route = (url: string, init?: RequestInit) => Response | Promise<Response>
function server(routes: Record<string, Route>) {
  const calls: Array<{ url: string; method: string; body: unknown }> = []
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const method = init?.method ?? 'GET'
    calls.push({ url, method, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    for (const [k, f] of Object.entries(routes)) if (`${method} ${url}`.match(new RegExp(k))) return f(url, init)
    return json({ detail: 'not here' }, 404)
  }))
  return calls
}
const DESK = { room: 'plan', title: 'Practice: your plan', loop: true, n: 1, topics: [{ topic: 'stats', name: 'Statistics' }], next_topic: 'stats' }

beforeEach(() => vi.spyOn(console, 'warn').mockImplementation(() => undefined))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('the loop desk in Arena v2', () => {
  it('asks a numeric question, posts the typed number, shows the result, records the sitting', async () => {
    const calls = server({
      'GET .*/arena/practice/plan/loop$': () => json(DESK),
      'POST .*/blocks/stats/next\\?room=plan$': () => json({ attempt_id: 'n1', topic: 'stats', mode: 'practice', reason: null, hints: 0, tries: 0, retry: false,
        question: { item_id: 'q1', text: 'What is the mean of 2, 4 and 6?', stem: null, options: null, format: 'numeric', source: 'Tutorial' } }),
      'POST .*/attempts/n1/answer$': () => json({ attempt_id: 'n1', topic: 'stats', mode: 'practice', correct: true, retry: false, final: true, shown: false, recorded: true, certified: false, answer: '4', solution: 'Add and divide by three.' }),
      'POST .*/arena/practice/plan/finish-loop$': () => json({ alone: 1, tried: 1, solo: { alone: 5, tried: 9 } })
    })
    render(<PracticeRoom o={ROOMS.plan!} room="plan" onLeave={() => undefined} />)
    await screen.findByText('What is the mean of 2, 4 and 6?')
    fireEvent.change(screen.getByLabelText('Your answer'), { target: { value: '4' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Right\. First try, no hints\..*Add and divide/)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Finish/ })))
    await screen.findByText(/5 of 9/)
    const answers = calls.filter((c) => /\/answer$/.test(c.url)).map((c) => c.body)
    expect(answers).toEqual([{ response: '4', seconds: expect.any(Number), shown: false }])
    expect(calls.at(-1)).toMatchObject({ method: 'POST', body: { attempts: ['n1'] } })
  })

  it('plays the fixed desk when the server says the loop desk is off', async () => {
    server({
      'GET .*/arena/practice/plan/loop$': () => json({ detail: 'fixed' }, 409),
      'GET .*/arena/practice/plan$': () => json({ room: 'plan', title: 'Practice: your plan', questions: [{ item_id: 't1', text: 'Fixed question?', stem: null, options: ['a', 'b'], skill: 'S', source: 'Tutorial' }] })
    })
    render(<PracticeRoom o={ROOMS.plan!} room="plan" onLeave={() => undefined} />)
    await screen.findByText('Fixed question?')
  })
})
