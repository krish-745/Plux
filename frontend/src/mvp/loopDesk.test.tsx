// @vitest-environment happy-dom
/* The Arena practice desk on the core loop: one question at a time, the mode shown, a retry after a wrong first try, a
   reveal as a give-up, the sitting recorded from the attempts. Under P1_PRACTISE=blocks (the server says 409) the fixed
   desk plays, which arenaLive.test.tsx covers. */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import ArenaScreen from './ArenaScreen'
import { Mvp } from './edition'
import { resetNotebook } from './notebook'
import { rightIndex } from './arenaApi'

const mvp = (ui: ReactNode) => render(<Mvp.Provider value>{ui}</Mvp.Provider>)
const go = (hash: string) =>
  act(() => {
    location.hash = hash
    window.dispatchEvent(new HashChangeEvent('hashchange'))
  })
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

const DESK = { room: 'trees', title: 'Practice: trees', loop: true, n: 2, topics: [{ topic: 'bst', name: 'BST' }], next_topic: 'bst' }
const ask = (id: string, mode: string, text: string, extra = {}) => ({
  attempt_id: id, topic: 'bst', mode, reason: null, hints: 0, tries: 0, retry: false,
  question: { item_id: `q_${id}`, text, stem: null, options: ['Pre', 'In'], source: 'Tutorial' }, ...extra
})

beforeEach(() => {
  resetNotebook()
  location.hash = ''
  vi.spyOn(console, 'warn').mockImplementation(() => undefined)
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('the loop desk (#arena/practice/trees)', () => {
  it('asks one question at a time: hint, a retry after a miss, a check question, a reveal, then records the sitting', async () => {
    let asked = 0
    const calls = server({
      'GET .*/arena/practice/trees/loop$': () => json(DESK),
      'POST .*/blocks/bst/next\\?room=trees$': () => json(ask(`a${++asked}`, asked === 1 ? 'practice' : 'confirm', asked === 1 ? 'Which traversal is sorted?' : 'Which gives sorted output?')),
      'POST .*/attempts/a1/hint$': () => json({ rung: 1, text: 'Think left, root, right.' }),
      'POST .*/attempts/a1/answer$': (_u, init) => {
        const b = JSON.parse(String(init?.body))
        return b.response === 0
          ? json({ attempt_id: 'a1', topic: 'bst', mode: 'practice', correct: false, retry: true, final: false, shown: false, recorded: false, certified: false })
          : json({ attempt_id: 'a1', topic: 'bst', mode: 'practice', correct: true, retry: false, final: true, shown: false, recorded: true, certified: false, answer: 'B. In', solution: 'In-order visits keys in order.' })
      },
      'POST .*/attempts/a2/answer$': () => json({ attempt_id: 'a2', topic: 'bst', mode: 'confirm', correct: null, retry: false, final: true, shown: true, recorded: true, certified: false, answer: 'B. In', solution: 'In-order.' }),
      'POST .*/arena/practice/trees/finish-loop$': () => json({ alone: 0, tried: 2, solo: { alone: 3, tried: 8 } })
    })
    go('arena/practice/trees')
    mvp(<ArenaScreen />)
    await screen.findByText('Which traversal is sorted?')
    expect(screen.getByText(/Practice · hints are free/)).toBeTruthy()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Nudge|Which way to think/ })))
    await screen.findByText('Think left, root, right.')
    // a wrong first try may be retried: the question stays, the tried option is closed
    fireEvent.click(screen.getByRole('radio', { name: /Pre$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Try once more/)
    expect((screen.getByRole('radio', { name: /Pre$/ }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(screen.getByRole('radio', { name: /In$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check again' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Right on the second go\..*In-order/)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Next question' })))
    // the loop's next pick is a check question: said so, and no hint ladder
    await screen.findByText('Which gives sorted output?')
    expect(screen.getByText(/One check question to confirm this topic/)).toBeTruthy()
    expect(screen.queryByRole('complementary', { name: 'Hints' })).toBeNull()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Show me' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Shown/)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Finish' })))
    await screen.findByText(/3 of 8 alone/)
    const posts = calls.filter((c) => c.method === 'POST').map((c) => ({ url: c.url.replace(/^.*\/api\/students\/[^/]+/, ''), body: c.body }))
    expect(posts.find((p) => p.url.endsWith('/attempts/a1/hint'))?.body).toEqual({ rung: 1 })
    const answers = posts.filter((p) => p.url.includes('/answer')).map((p) => p.body)
    expect(answers[0]).toMatchObject({ response: 0, shown: false })
    expect(answers[1]).toMatchObject({ response: 1, shown: false })
    expect(answers[2]).toMatchObject({ response: null, shown: true })
    expect(posts.at(-1)).toEqual({ url: '/arena/practice/trees/finish-loop', body: { attempts: ['a1', 'a2'] } })
  })

  it('takes a typed number and a pick-several answer as typed', async () => {
    let n = 0
    const calls = server({
      'GET .*/arena/practice/trees/loop$': () => json({ ...DESK, n: 2 }),
      'POST .*/blocks/bst/next': () => {
        n += 1
        return json({ attempt_id: `m${n}`, topic: 'bst', mode: 'practice', reason: null, hints: 0, tries: 0, retry: false,
          question: n === 1 ? { item_id: 'q1', text: 'How many nodes?', stem: null, options: null, format: 'numeric', source: 'Tutorial' }
            : { item_id: 'q2', text: 'Which are balanced?', stem: null, options: ['AVL', 'Red-black', 'Linked list'], format: 'msq', source: 'Tutorial' } })
      },
      'POST .*/attempts/m\\d/answer$': () => json({ attempt_id: 'x', topic: 'bst', mode: 'practice', correct: true, retry: false, final: true, shown: false, recorded: true, certified: false, answer: '7', solution: 'Count them.' }),
      'POST .*/finish-loop$': () => json({ alone: 2, tried: 2, solo: { alone: 2, tried: 2 } })
    })
    go('arena/practice/trees')
    mvp(<ArenaScreen />)
    await screen.findByText('How many nodes?')
    fireEvent.change(screen.getByLabelText('Your answer'), { target: { value: '7' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    await act(async () => fireEvent.click(await screen.findByRole('button', { name: 'Next question' })))
    await screen.findByText('Which are balanced?')
    fireEvent.click(screen.getByRole('checkbox', { name: /AVL/ }))
    fireEvent.click(screen.getByRole('checkbox', { name: /Red-black/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    const answers = calls.filter((c) => /\/answer$/.test(c.url)).map((c) => (c.body as { response: unknown }).response)
    expect(answers).toEqual(['7', [0, 1]])
  })

  it('says so when nothing is left to ask, and posts no sitting', async () => {
    const calls = server({
      'GET .*/arena/practice/trees/loop$': () => json({ ...DESK, next_topic: 'bst' }),
      'POST .*/blocks/bst/next': () => json({ attempt_id: null, topic: 'bst', mode: 'review', reason: 'proven; next review later', question: null })
    })
    go('arena/practice/trees')
    mvp(<ArenaScreen />)
    await screen.findByText(/Nothing to ask on this desk right now/)
    expect(calls.some((c) => /finish/.test(c.url))).toBe(false)
  })

  it('reads the right option from the answer text', () => {
    expect(rightIndex('B. In', ['Pre', 'In'])).toBe(1)
    expect(rightIndex('In', ['Pre', 'In'])).toBe(1)
    expect(rightIndex(null, ['Pre', 'In'])).toBe(-1)
  })
})
