// @vitest-environment happy-dom
/* T264 / T279 C34, C36, C37: the Arena's live rooms against a mocked server. Writes change the screen only after a 2xx. */
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import ArenaScreen from '@/mvp/ArenaScreen'
import V2Mock from '@/riffs/arena/v2/Mock'
import { ROOMS } from '@/riffs/arena/v2/data'
import { arena } from '@/mvp/arena'
import { Mvp } from '@/mvp/edition'
import { resetNotebook } from '@/mvp/notebook'

const mvp = (ui: ReactNode) => render(<Mvp.Provider value>{ui}</Mvp.Provider>)
const go = (hash: string) =>
  act(() => {
    location.hash = hash
    window.dispatchEvent(new HashChangeEvent('hashchange'))
  })
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

const LIVE = {
  minutes: 20,
  ready: true,
  questions: [
    { item_id: 'a', format: 'mcq', text: 'Which is linear?', options: ['O(n)', 'O(n²)'], topic_name: 'Heaps' },
    { item_id: 'n', format: 'numeric', text: 'How many stations?', options: null, topic_name: 'Counting' }
  ]
}
type Route = (url: string, init?: RequestInit) => Response | Promise<Response>
function server(routes: Record<string, Route>) {
  const calls: Array<{ url: string; method: string; body: unknown }> = []
  const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const method = init?.method ?? 'GET'
    calls.push({ url, method, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    for (const [k, f] of Object.entries(routes)) if (`${method} ${url}`.match(new RegExp(k))) return f(url, init)
    return json({ detail: 'not here' }, 404)
  })
  vi.stubGlobal('fetch', fetch)
  return calls
}

beforeEach(() => {
  resetNotebook()
  arena.results.splice(0)
  location.hash = ''
  vi.spyOn(console, 'warn').mockImplementation(() => undefined)
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('the live mock (#arena/mock)', () => {
  it('takes a typed number, posts it, and marks by the server', async () => {
    const calls = server({
      'GET .*/mock$': () => json(LIVE),
      'POST .*/mock/answers$': () => json({ results: [{ item_id: 'a', correct: true, answer: 'A. O(n)' }, { item_id: 'n', correct: true, answer: '14' }], right: 2, of: 2, within_time: true })
    })
    go('arena/mock')
    mvp(<ArenaScreen />)
    await screen.findByText((_, el) => el?.tagName === 'LI' && /^2\s*questions$/.test(el.textContent ?? ''))
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    fireEvent.click(screen.getByRole('radio', { name: /O\(n\)$/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    fireEvent.change(screen.getByPlaceholderText('Type a number'), { target: { value: ' 14 ' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.body).toMatchObject({ answers: [{ item_id: 'a', response: 0 }, { item_id: 'n', response: '14' }] })
    await screen.findByText('All 2. First try.')
    expect(arena.results).toHaveLength(0) // a live run is the server's record, not kept twice in memory
  })

  it('a 409 shows the server’s why, keeps the test open, and records nothing', async () => {
    server({
      'GET .*/mock$': () => json(LIVE),
      'POST .*/mock/answers$': () => json({ detail: 'The mock test unlocks once you’ve practised 3 topics.' }, 409)
    })
    go('arena/mock')
    mvp(<ArenaScreen />)
    await screen.findByText((_, el) => el?.tagName === 'LI' && /^2\s*questions$/.test(el.textContent ?? ''))
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    expect((await screen.findByRole('alert')).textContent).toMatch(/practised 3 topics/)
    expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy()
    expect(screen.getByText('How many stations?')).toBeTruthy()
    expect(arena.results).toHaveLength(0)
    expect(screen.queryByText('Answer not shown.')).toBeNull()
  })

  it('a closed live mock says why, and its sample run posts nothing', async () => {
    const calls = server({ 'GET .*/mock$': () => json({ minutes: 20, ready: false, questions: [], why: 'Practise 3 of this week’s topics first.' }) })
    go('arena/mock')
    mvp(<ArenaScreen />)
    await screen.findByText(/Practise 3 of this week’s topics first\./)
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    expect(screen.getByText('Sample questions, not counted')).toBeTruthy()
    for (let i = 0; i < 4; i++) fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([])
  })

  it('C34: with the server down a paper mock plays its sample on its own clock and posts nothing', async () => {
    const calls = server({ 'GET .*/arena/paper/osmid$': () => Promise.reject(new TypeError('fetch failed')) })
    go('arena/mock/os-midsem')
    mvp(<ArenaScreen />)
    await screen.findByText((_, el) => el?.tagName === 'LI' && /^25\s*minutes$/.test(el.textContent ?? ''))
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    expect(screen.getByText(/average waiting time under SJF/)).toBeTruthy()
    expect(screen.getByText('Sample questions, not counted')).toBeTruthy()
    for (let i = 0; i < 4; i++) fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([])
    expect(calls.some((c) => c.url.endsWith('/mock'))).toBe(false)
  })

  it('round 3: a paper mock is the server’s past paper, on its minutes, posted to its own route', async () => {
    const calls = server({
      'GET .*/arena/paper/osmid$': () => json({ room: 'osmid', minutes: 25, ready: true, why: null, questions: [{ item_id: 'p1', format: 'mcq', text: 'Which avoids convoy?', stem: null, options: ['FCFS', 'RR'], skill: 'Scheduling', source: 'PYQ' }] }),
      'POST .*/arena/paper/osmid/submit$': () => json({ right: 1, of: 1, results: [{ item_id: 'p1', correct: true, answer: 'B. RR', answer_index: 1, solution: null }] })
    })
    go('arena/mock/os-midsem')
    mvp(<ArenaScreen />)
    await screen.findByText((_, el) => el?.tagName === 'LI' && /^1\s*questions$/.test(el.textContent ?? ''))
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    fireEvent.click(screen.getByRole('radio', { name: /RR$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.url).toMatch(/\/arena\/paper\/osmid\/submit$/)
    expect(post.body).toMatchObject({ answers: [{ item_id: 'p1', response: 1 }] })
    expect(calls.some((c) => /\/mock(\/answers)?$/.test(c.url))).toBe(false)
    await screen.findByText('All 1. First try.')
    expect(arena.results).toHaveLength(0)
  })
})

describe('review fix 2: a paper submit after a lost reply', () => {
  const PAPER = { room: 'osmid', minutes: 25, ready: true, why: null, questions: [{ item_id: 'p1', format: 'mcq', text: 'Which avoids convoy?', stem: null, options: ['FCFS', 'RR'], skill: 'Scheduling', source: 'PYQ' }] }
  const closed = () => json({ detail: 'open this room first; nothing was served' }, 409)

  it('v1: a 409 reads the record and says it was already marked, not "can’t mark"', async () => {
    const calls = server({
      'GET .*/arena/paper/osmid$': () => json(PAPER),
      'POST .*/arena/paper/osmid/submit$': closed,
      'GET .*/arena$': () => json({ levels: {}, played: [{ id: 'r', room: 'osmid', title: 'OS mid-sem paper', state: 'practice', headline: '1 of 1 right.', at: new Date().toISOString() }] })
    })
    render(<V2Mock o={ROOMS.osmid!} goal="backend" levels={{}} paper="os-midsem" axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
    fireEvent.click(await screen.findByRole('radio', { name: /RR$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Submit/ })))
    const alert = await screen.findByRole('alert')
    await waitFor(() => expect(alert.textContent).toMatch(/already marked: 1 of 1 right\./))
    expect(alert.textContent).not.toMatch(/can't mark|can’t mark/)
    expect(calls.some((c) => c.method === 'GET' && /\/arena$/.test(c.url))).toBe(true)
  })

  it('/mvp: with no run in the record it says the paper may already be marked', async () => {
    server({ 'GET .*/arena/paper/osmid$': () => json(PAPER), 'POST .*/arena/paper/osmid/submit$': closed, 'GET .*/arena$': () => json({ played: [] }) })
    go('arena/mock/os-midsem')
    mvp(<ArenaScreen />)
    await screen.findByText((_, el) => el?.tagName === 'LI' && /^1\s*questions$/.test(el.textContent ?? ''))
    fireEvent.click(screen.getByRole('button', { name: /Start/ }))
    fireEvent.click(screen.getByRole('radio', { name: /RR$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Submit' })))
    expect((await screen.findByRole('alert')).textContent).toMatch(/may already be marked/)
    expect(arena.results).toHaveLength(0)
  })

  it('a 409 on the OA mock still says the server’s why (it isn’t a paper)', async () => {
    server({ 'GET .*/mock$': () => json(LIVE), 'POST .*/mock/answers$': () => json({ detail: 'unlocks once you’ve practised 3 topics' }, 409) })
    render(<V2Mock o={ROOMS.oa!} goal="backend" levels={{}} axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
    await screen.findByText('Which is linear?')
    fireEvent.click(screen.getByRole('button', { name: /^Next/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Submit/ })))
    expect((await screen.findByRole('alert')).textContent).toMatch(/can't mark this mock yet\. unlocks once/)
  })
})

describe('practice and past results on the server (round 3)', () => {
  const DESK = { room: 'trees', title: 'Practice: trees', questions: [{ item_id: 't1', text: 'Which traversal is sorted?', stem: null, options: ['Pre', 'In'], skill: 'BST', source: 'Tutorial' }] }

  it('a live desk: hint from the server, check after a 2xx, finish records it', async () => {
    const calls = server({
      'GET .*/arena/practice/trees$': () => json(DESK),
      'POST .*/items/t1/hint$': () => json({ rung: 1, text: 'Think left, root, right.' }),
      'POST .*/arena/practice/trees/check$': () => json({ item_id: 't1', correct: true, shown: false, answer: 'B. In', answer_index: 1, solution: 'In-order visits keys in order.' }),
      'POST .*/arena/practice/trees/finish$': () => json({ alone: 0, tried: 1, solo: { alone: 4, tried: 9 } })
    })
    go('arena/practice/trees')
    mvp(<ArenaScreen />)
    await screen.findByText('Which traversal is sorted?')
    expect(screen.queryByText('Sample questions, not counted')).toBeNull()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Nudge|Which way to think/ })))
    await screen.findByText('Think left, root, right.')
    fireEvent.click(screen.getByRole('radio', { name: /In$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Right, with a nudge\..*In-order/)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Finish' })))
    await screen.findByText(/4 of 9 alone/)
    const posts = calls.filter((c) => c.method === 'POST' && /practice/.test(c.url)).map((c) => c.body)
    expect(posts).toEqual([
      { item_id: 't1', response: 1, shown: false },
      { tries: [{ item_id: 't1', response: 1, shown: false, hints: 1 }] }
    ])
  })

  it('a refused check keeps the pick, says why, and shows no verdict', async () => {
    server({ 'GET .*/arena/practice/trees$': () => json(DESK), 'POST .*/check$': () => json({ detail: 'open this room first; nothing was served' }, 409) })
    go('arena/practice/trees')
    mvp(<ArenaScreen />)
    fireEvent.click(await screen.findByRole('radio', { name: /In$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    expect((await screen.findByRole('alert')).textContent).toMatch(/Not checked\. open this room first/)
    expect(screen.queryByRole('status')).toBeNull()
    expect(screen.getByRole('radio', { name: /In$/ }).getAttribute('aria-checked')).toBe('true')
  })

  it('a room the server has no desk for plays the sample and posts nothing', async () => {
    const calls = server({})
    go('arena/practice/graphs')
    mvp(<ArenaScreen />)
    await screen.findByText('Sample questions, not counted')
    fireEvent.click(screen.getAllByRole('radio')[0]!)
    fireEvent.click(screen.getByRole('button', { name: 'Check' }))
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
  })

  it('Past results read the server’s record, newest first', async () => {
    server({ 'GET .*/arena$': () => json({ played: [
      { id: '1', room: 'osmid', title: 'OS mid-sem paper', state: 'practice', headline: '0 of 5 right.', at: new Date().toISOString() },
      { id: '2', room: 'oa', title: 'Online assessment mock', state: 'counted', headline: '6 of 8 right.', at: new Date().toISOString() }
    ] }) })
    go('')
    mvp(<ArenaScreen />)
    await screen.findByText('Online assessment mock')
    const titles = [...document.querySelectorAll('.an-results b')].map((b) => b.textContent)
    expect(titles).toEqual(['Online assessment mock', 'OS mid-sem paper'])
    expect(screen.queryByText('OA mock: arrays')).toBeNull() // the sample list is gone once the record is live
  })
})

describe('the pinned v2 mock room', () => {
  it('at time-out a failing post is sent once, and the room stays open with the error', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: false, toFake: ['setInterval', 'clearInterval', 'setTimeout', 'clearTimeout', 'performance'] })
    const calls = server({ 'GET .*/mock$': () => json(LIVE), 'POST .*/mock/answers$': () => Promise.reject(new TypeError('fetch failed')) })
    try {
      render(<V2Mock o={ROOMS.oa!} goal="backend" levels={{}} axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
      await act(async () => {
        await vi.advanceTimersByTimeAsync(10)
      })
      expect(screen.getByText('Which is linear?')).toBeTruthy()
      await act(async () => {
        await vi.advanceTimersByTimeAsync(20 * 60 * 1000 + 1000)
      })
      await act(async () => {
        await vi.advanceTimersByTimeAsync(5000)
      })
      expect(calls.filter((c) => c.method === 'POST')).toHaveLength(1)
      expect(screen.getByRole('alert').textContent).toMatch(/isn’t answering/)
      expect(screen.getByText('Which is linear?')).toBeTruthy()
    } finally {
      vi.useRealTimers()
    }
  })

  it('round 3: a typed number is posted trimmed, and a 409 keeps the room open with the server’s why', async () => {
    const calls = server({ 'GET .*/mock$': () => json(LIVE), 'POST .*/mock/answers$': () => json({ detail: 'that is not this mock' }, 409) })
    render(<V2Mock o={ROOMS.oa!} goal="backend" levels={{}} axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
    await screen.findByText('Which is linear?')
    fireEvent.click(screen.getByRole('button', { name: /^Next/ }))
    fireEvent.change(screen.getByPlaceholderText('Type a number'), { target: { value: ' 14 ' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Submit 1 of 2/ })))
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({ answers: [{ item_id: 'a', response: null }, { item_id: 'n', response: '14' }] })
    expect((await screen.findByRole('alert')).textContent).toMatch(/that is not this mock/)
    expect((screen.getByPlaceholderText('Type a number') as HTMLInputElement).value).toBe(' 14 ')
  })

  it('round 3: a closed mock shows the server’s why and starts nothing', async () => {
    const calls = server({ 'GET .*/mock$': () => json({ minutes: 20, ready: false, questions: [], why: 'Practise 3 of this week’s topics first.' }) })
    render(<V2Mock o={ROOMS.oa!} goal="backend" levels={{}} axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/Practise 3 of this week’s topics first/)
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
  })

  it('round 3: the OS paper loads from its route and is marked there, with the server’s answer index', async () => {
    const calls = server({
      'GET .*/arena/paper/osmid$': () => json({ room: 'osmid', minutes: 25, ready: true, why: null, questions: [{ item_id: 'p1', format: 'mcq', text: 'Which avoids convoy?', stem: null, options: ['FCFS', 'RR'], skill: 'Scheduling', source: 'PYQ' }] }),
      'POST .*/arena/paper/osmid/submit$': () => json({ right: 0, of: 1, results: [{ item_id: 'p1', correct: false, answer: 'RR', answer_index: 1, solution: null }] }),
      'GET .*/arena$': () => json({ levels: {} })
    })
    render(<V2Mock o={ROOMS.osmid!} goal="backend" levels={{}} paper="os-midsem" axis={{ k: 'Speed', you: 2 }} onLeave={() => undefined} />)
    fireEvent.click(await screen.findByRole('radio', { name: /FCFS$/ }))
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Submit/ })))
    expect(calls.find((c) => c.method === 'POST')!.url).toMatch(/\/arena\/paper\/osmid\/submit$/)
    await screen.findByText(/recorded as practice/)
    expect(screen.getByText(/You: FCFS · Right: RR/)).toBeTruthy()
  })
})

describe('rapid fire (#arena/rapid)', () => {
  it('a live round: typed number, verdict, then done; Don’t know posts no response', async () => {
    let asked = 0
    const calls = server({
      'POST .*/rapid-fire/next$': () =>
        asked < 2
          ? json({ done: false, topic: { name: 'Disjoint sets' }, progress: { asked, min: 1, max: 2 }, question: { item_id: `q${asked}`, format: asked ? 'mcq' : 'numeric', text: asked ? 'Pick' : 'How many sets?', options: asked ? ['one', 'two'] : null, sources: [] } })
          : json({ done: true, reason: 'settled', progress: { asked, min: 1, max: 2 } }),
      'POST .*/rapid-fire/answer$': (_, init) => {
        const b = JSON.parse(String(init!.body))
        asked++
        return json({ correct: b.response === '3', dont_know: b.dont_know, done: asked >= 2, progress: { asked, min: 1, max: 2 }, answer: asked === 1 ? '3' : 'A. one', week_one: asked >= 2 ? { tested_items: 2, replanned: true } : undefined })
      }
    })
    go('arena/rapid')
    mvp(<ArenaScreen />)
    fireEvent.change(await screen.findByPlaceholderText('Type a number'), { target: { value: '3' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Check' })))
    expect((await screen.findByRole('status')).textContent).toMatch(/Right\..*The answer: 3/)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Next question' })))
    await screen.findByText('Pick')
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Don’t know' })))
    await act(async () => fireEvent.click(await screen.findByRole('button', { name: 'See how it went' })))
    expect(screen.getByText('1 of 2 right')).toBeTruthy()
    expect(screen.getByText(/2 answers went into your starting levels, and your plan moved/)).toBeTruthy()
    const answers = calls.filter((c) => c.url.endsWith('/answer')).map((c) => c.body)
    expect(answers).toEqual([
      { item_id: 'q0', response: '3', dont_know: false, seconds: expect.any(Number) },
      { item_id: 'q1', response: null, dont_know: true, seconds: expect.any(Number) }
    ])
  })

  it('review fix 4: an unreadable question is an error with a retry, not the end of the round', async () => {
    let n = 0
    server({
      'POST .*/rapid-fire/next$': () =>
        n++ === 0
          ? json({ done: false, progress: { asked: 1, min: 3, max: 8 }, question: { item_id: 'bad', format: 'mcq', text: 'Pick', options: [] } })
          : json({ done: false, progress: { asked: 1, min: 3, max: 8 }, topic: { name: 'Heaps' }, question: { item_id: 'ok', format: 'mcq', text: 'Which is linear?', options: ['O(n)', 'O(n²)'] } })
    })
    go('arena/rapid')
    mvp(<ArenaScreen />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/round isn’t over/)
    expect(screen.queryByText(/round is done/)).toBeNull()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Try again' })))
    await screen.findByText('Which is linear?')
  })

  it('with the server down it shows why and offers no question to answer', async () => {
    const calls = server({ 'POST .*/rapid-fire/next$': () => Promise.reject(new TypeError('fetch failed')) })
    go('arena/rapid')
    mvp(<ArenaScreen />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/isn’t answering/)
    expect(screen.queryByRole('radio')).toBeNull()
    expect(calls.filter((c) => c.url.endsWith('/answer'))).toEqual([])
  })
})

describe('GATE and Quant rooms', () => {
  it('GATE: an answer shows Saved only after the server keeps it; a refusal is said', async () => {
    const q = { position: 1, section: 'Technical', format: 'nat', text: 'How many?', options: null, marks: 2 }
    const st = { id: '1', name: 'Form 1', duration_s: 10800, max_marks: 100, sections: [], status: 'in_progress', attempt_id: 'u1', remaining_s: 600, responses: {}, questions: [q] }
    let refuse = true
    server({
      'GET .*/mock/gate/1$': () => json(st),
      'PUT .*/mock/gate/1/answers/1$': () => (refuse ? json({ detail: 'response does not match this question’s choices or numeric entry format' }, 422) : json({ ...st, responses: { 1: '4.5' } }))
    })
    go('arena/gate/1')
    mvp(<ArenaScreen />)
    const box = await screen.findByPlaceholderText('Type a number')
    fireEvent.change(box, { target: { value: '4.5' } })
    await act(async () => fireEvent.keyDown(box, { key: 'Enter' }))
    expect((await screen.findByRole('alert')).textContent).toMatch(/Not saved \(error 422\)/)
    expect(screen.queryByText('Saved')).toBeNull()
    refuse = false
    await act(async () => fireEvent.keyDown(box, { key: 'Enter' }))
    await screen.findByText('Saved')
  })

  it('review fix 1: "12" typed while "1" is saving stays a draft', async () => {
    const q = { position: 1, section: 'Technical', format: 'nat', text: 'How many?', options: null, marks: 2 }
    const st = { id: '1', name: 'Form 1', duration_s: 10800, max_marks: 100, sections: [], status: 'in_progress', attempt_id: 'u1', remaining_s: 600, responses: {}, questions: [q] }
    let release: (r: Response) => void = () => undefined
    const calls = server({
      'GET .*/mock/gate/1$': () => json(st),
      'PUT .*/mock/gate/1/answers/1$': () => new Promise<Response>((r) => (release = r))
    })
    go('arena/gate/1')
    mvp(<ArenaScreen />)
    const box = (await screen.findByPlaceholderText('Type a number')) as HTMLInputElement
    fireEvent.change(box, { target: { value: '1' } })
    await act(async () => fireEvent.keyDown(box, { key: 'Enter' }))
    fireEvent.change(box, { target: { value: '12' } })
    await act(async () => release(json({ ...st, responses: { 1: '1' } })))
    expect(calls.filter((c) => c.method === 'PUT').map((c) => (c.body as { response: string }).response)).toEqual(['1'])
    expect(box.value).toBe('12')
    expect(screen.queryByText('Saved')).toBeNull()
  })

  it('review fix 3: re-entering the saved value shows Saved again', async () => {
    const q = { position: 1, section: 'Technical', format: 'nat', text: 'How many?', options: null, marks: 2 }
    const st = { id: '1', name: 'Form 1', duration_s: 10800, max_marks: 100, sections: [], status: 'in_progress', attempt_id: 'u1', remaining_s: 600, responses: { 1: '4' }, questions: [q] }
    const calls = server({ 'GET .*/mock/gate/1$': () => json(st) })
    go('arena/gate/1')
    mvp(<ArenaScreen />)
    const box = await screen.findByPlaceholderText('Type a number')
    await screen.findByText('Saved')
    fireEvent.change(box, { target: { value: '5' } })
    expect(screen.queryByText('Saved')).toBeNull()
    fireEvent.change(box, { target: { value: '4' } })
    await act(async () => fireEvent.keyDown(box, { key: 'Enter' }))
    await screen.findByText('Saved')
    expect(calls.filter((c) => c.method === 'PUT')).toEqual([])
  })

  it('review fix 2: when the GATE clock runs out the attempt is read again and the result shows', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: false, toFake: ['setInterval', 'clearInterval'] })
    const q = { position: 1, section: 'Technical', format: 'mcq', text: 'Pick', options: ['a', 'b'], marks: 1 }
    const live = { id: '1', name: 'Form 1', duration_s: 10800, max_marks: 100, sections: [], status: 'in_progress', attempt_id: 'u1', remaining_s: 2, responses: {}, questions: [q] }
    const marks = { numerator: 0, denominator: 1 }
    const done = { ...live, status: 'complete', remaining_s: 0, reason: 'time_limit', result: { marks, max_marks: 100, correct: 0, wrong: 0, unanswered: 1, sections: [{ name: 'Technical', marks, max_marks: 85, correct: 0, wrong: 0, unanswered: 1 }] } }
    let reads = 0
    const calls = server({ 'GET .*/mock/gate/1$': () => json(reads++ === 0 ? live : done) })
    try {
      go('arena/gate/1')
      mvp(<ArenaScreen />)
      await act(async () => {
        await vi.advanceTimersByTimeAsync(10)
      })
      expect(screen.getByText('Pick')).toBeTruthy()
      await act(async () => {
        await vi.advanceTimersByTimeAsync(3000)
      })
      expect(calls.filter((c) => c.method === 'GET' && c.url.endsWith('/gate/1'))).toHaveLength(2)
      expect(screen.getByText(/0 right, 0 wrong, 1 left blank/)).toBeTruthy()
    } finally {
      vi.useRealTimers()
    }
  })

  it('a short-slots Quant form says why it can’t start', async () => {
    server({ 'GET .*/mock/quant/2$': () => json({ name: 'Form 2', sections: [], status: 'short_slots', short_slots: [{}, {}] }) })
    go('arena/quant/2')
    mvp(<ArenaScreen />)
    expect((await screen.findByRole('status')).textContent).toMatch(/2 question slots have no checked question yet/)
  })

  it('GATE off on the server: the room says so', async () => {
    server({ 'GET .*/mock/gate$': () => json({ detail: 'GATE draft mock is disabled' }, 404) })
    go('arena/gate')
    mvp(<ArenaScreen />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/GATE draft mock is disabled/)
  })

  it('Quant: a 409 reloads the current step and says why', async () => {
    const qstate = { name: 'Form 1', sections: [{ name: 'Maths', questions: 2, time_limit_s: 600 }], status: 'question', step: 1, section: 0, position: 2, remaining_s: 500, question: { format: 'numeric', text: 'Sum?', options: null } }
    const calls = server({
      'GET .*/mock/quant/1$': () => json(qstate),
      'POST .*/mock/quant/1/action$': () => json({ detail: 'the Quant mock moved on; reload to get the current step' }, 409)
    })
    go('arena/quant/1')
    mvp(<ArenaScreen />)
    fireEvent.change(await screen.findByPlaceholderText('Type a number'), { target: { value: '1/2' } })
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Answer' })))
    expect((await screen.findByRole('alert')).textContent).toMatch(/moved on/)
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({ type: 'answer', step: 1, response: '1/2' })
    await waitFor(() => expect(calls.filter((c) => c.method === 'GET' && c.url.endsWith('/quant/1')).length).toBe(2))
  })
})
