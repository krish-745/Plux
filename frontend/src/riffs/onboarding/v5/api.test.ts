/**
 * The onboarding adapter (api.ts), T262: a full onboarding to finish with the check graded by /check/answer, answers
 * in each format's shape, refusals as errors, and a hung backend giving up within TIMEOUT_MS.
 *
 * The live run (ONB_LIVE=1) goes to the shared backend on 127.0.0.1:8001 and makes a new student there.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as api from './api'
import { ApiError, TIMEOUT_MS, responseFor } from './api'

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('responseFor: the answer as /check/answer grades it', () => {
  const opts = ['A one', 'B two', 'C three', 'D four']
  it('mcq sends the option index', () => expect(responseFor('mcq', opts, ['C three'])).toBe(2))
  it('msq sends every picked index, in order', () => expect(responseFor('msq', opts, ['D four', 'A one'])).toEqual([0, 3]))
  it('numeric sends the typed text', () => expect(responseFor('numeric', [], [' 42.5 '])).toBe('42.5'))
  it('a question with no options is typed, whatever its format says', () => expect(responseFor(undefined, [], ['7'])).toBe('7'))
})

describe('a full onboarding against a fake backend', () => {
  it('saves every step, grades each check answer, and finishes', async () => {
    const bank = [
      { item_id: 'q-mcq', format: 'mcq', text: 'Pick one', stem: null, options: ['a', 'b', 'c'] },
      { item_id: 'q-msq', format: 'msq', text: 'Pick all', stem: null, options: ['a', 'b', 'c'] },
      { item_id: 'q-num', format: 'numeric', text: 'How many?', stem: null, options: null }
    ]
    const keys: Record<string, unknown> = { 'q-mcq': 1, 'q-msq': [0, 2], 'q-num': '3' }
    const calls: { method: string; path: string; body: any }[] = []
    let asked = 0
    vi.stubGlobal('fetch', vi.fn(async (url: string, init: RequestInit = {}) => {
      const path = url.replace('/api/onboarding', '')
      const body = init.body ? JSON.parse(String(init.body)) : undefined
      calls.push({ method: init.method ?? 'GET', path, body })
      if (path === '' && init.method === 'POST') return json(200, { id: 'd1' })
      if (path.startsWith('/options')) return json(200, { programmes: [], goals: [], mapped_goals: [], limits: { check_cap: 3 } })
      if (init.method === 'PATCH') return json(200, { saved: body.step, next_step: 'x' })
      if (path === '/d1/check/next') return json(200, asked < bank.length ? { done: false, subject: { code: 'S', name: 'Subj' }, question: bank[asked] } : { done: true })
      if (path === '/d1/check/answer') {
        asked += 1
        return json(200, { correct: JSON.stringify(body.response) === JSON.stringify(keys[body.item_id]), dont_know: false, answer: null })
      }
      if (path === '/d1/finish') return json(200, { student_id: 'U9', reveal: { student_id: 'U9' } })
      return json(404, { detail: 'not found' })
    }))

    const { id } = await api.start()
    await api.options()
    await api.step(id, 'who', { name: 'Asha' })
    await api.step(id, 'background', { programme: 'B.Tech', semester: 3, not_passed: [], cgpa: 7.8, grades: { CSX03: 8 } })
    const graded = []
    for (let n = await api.checkNext(id); !n.done && n.question; n = await api.checkNext(id)) {
      const q = n.question
      const picks = q.format === 'numeric' ? ['3'] : q.format === 'msq' ? ['a', 'c'] : ['b']
      graded.push(await api.answer(id, 'check', { item_id: q.item_id, response: responseFor(q.format, q.options ?? [], picks), dont_know: false, seconds: 3 }))
    }
    const done = await api.finish(id)

    expect(graded.map((g) => g.correct)).toEqual([true, true, true])
    expect(calls.filter((c) => c.path === '/d1/check/answer').map((c) => c.body.response)).toEqual([1, [0, 2], '3'])
    expect(calls.find((c) => c.body?.step === 'background')!.body.value).toMatchObject({ cgpa: 7.8, grades: { CSX03: 8 } })
    expect(done.student_id).toBe('U9')
  })

  it('turns a refusal into an ApiError with the backend’s words', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(409, { detail: 'still to answer: sharpen' })))
    await expect(api.finish('d1')).rejects.toMatchObject({ status: 409, message: 'still to answer: sharpen' })
  })

  it('reads a validation list (422) as one line', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(422, { detail: [{ msg: 'too long' }, { msg: 'no numbers' }] })))
    await expect(api.step('d1', 'who', { name: '1' })).rejects.toMatchObject({ status: 422, message: 'too long; no numbers' })
  })
})

describe('a hung backend', () => {
  /** A fetch that never answers, but stops when its signal aborts (as the browser's does). */
  const hang = vi.fn((_url: string, init: RequestInit = {}) => new Promise<Response>((_, reject) => {
    init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))
  }))

  it('gives up on a save after TIMEOUT_MS, with status 0 and a line to show', async () => {
    vi.useFakeTimers()
    vi.stubGlobal('fetch', hang)
    const saving = api.step('d1', 'time', { hours_per_week: 6, session_minutes: 30, learn_by: [] })
    const caught = saving.catch((e: unknown) => e)
    await vi.advanceTimersByTimeAsync(TIMEOUT_MS - 1)
    let settled = false
    void caught.then(() => (settled = true))
    await Promise.resolve()
    expect(settled).toBe(false)
    await vi.advanceTimersByTimeAsync(1)
    const e = await caught
    expect(e).toBeInstanceOf(ApiError)
    expect((e as ApiError).status).toBe(0)
    expect((e as ApiError).message).toMatch(/didn’t answer in 6 seconds/)
  })

  it('every call carries the timeout: next, answer, skip, teach, about', async () => {
    vi.useFakeTimers()
    vi.stubGlobal('fetch', hang)
    const all = [api.checkNext('d1'), api.answer('d1', 'check', { item_id: 'x', response: 0, dont_know: false, seconds: 1 }), api.checkSkip('d1'), api.teach('d1', null), api.about('d1', ''), api.claimsAuto('d1')]
      .map((p) => p.then(() => 'ok', (e: ApiError) => e.status))
    await vi.advanceTimersByTimeAsync(TIMEOUT_MS)
    expect(await Promise.all(all)).toEqual([0, 0, 0, 0, 0, 0])
  })

  it('a refused connection is an ApiError too, not a raw TypeError', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => {
      throw new TypeError('fetch failed')
    }))
    await expect(api.start()).rejects.toMatchObject({ status: 0, message: 'the server didn’t answer' })
  })
})

/* Opt-in: ONB_LIVE=1 vitest run src/riffs/onboarding/v5/api.test.ts. Makes a new student on 127.0.0.1:8001. */
describe.skipIf(!process.env.ONB_LIVE)('live: a full onboarding on 127.0.0.1:8001', () => {
  it('finishes with check answers graded by /check/answer', async () => {
    const real = globalThis.fetch
    vi.stubGlobal('fetch', (url: string, init?: RequestInit) => real(`http://127.0.0.1:8001${url}`, init))
    const o = await api.options()
    const cse = o.programmes.find((p) => /Computer Science/.test(p.name))!.name
    const { id } = await api.start()
    await api.step(id, 'who', { name: 'Lanelive' })
    await api.step(id, 'consent', { adult: true, store_answers: true })
    await api.teach(id, null)
    await api.step(id, 'goals', { lead: 'GOAL_SDE', others: [] })
    const cores = (await api.options({ semester: 3, programme: cse })).past_cores ?? []
    const grades = Object.fromEntries(cores.slice(0, 2).map((c) => [c.code, 8]))
    await api.step(id, 'background', { programme: cse, semester: 3, not_passed: [], cgpa: 7.8, grades })
    await api.claimsAuto(id)
    const graded: api.ApiGraded[] = []
    for (let n = await api.checkNext(id); !n.done && n.question; n = await api.checkNext(id)) {
      const q = n.question
      const picks = q.format === 'numeric' ? ['1'] : (q.options ?? []).slice(0, q.format === 'msq' ? 2 : 1)
      graded.push(await api.answer(id, 'check', { item_id: q.item_id, response: responseFor(q.format, q.options ?? [], picks), dont_know: false, seconds: 3 }))
    }
    await api.step(id, 'time', { hours_per_week: 6, session_minutes: 30, learn_by: ['practice'] })
    await api.step(id, 'voice', { voice: 'warm' })
    await api.about(id, '')
    const done = await api.finish(id)
    console.info(`[live] draft ${id} → ${done.student_id}; check graded: ${graded.map((g) => g.correct).join(', ')}`)
    expect(graded.length).toBeGreaterThan(0)
    expect(graded.every((g) => typeof g.correct === 'boolean')).toBe(true)
    expect(done.student_id).toMatch(/^U\d+/)
  }, 60000)
})

/* Opt-in too (it waits TIMEOUT_MS for real): a socket that accepts and never answers, as a hung backend does. */
describe.skipIf(!process.env.ONB_LIVE)('live: a real hung socket', () => {
  it('the save gives up within a few seconds', async () => {
    const net = await import('node:net')
    const held: import('node:net').Socket[] = []
    const server = net.createServer((s) => void held.push(s)).listen(0, '127.0.0.1')
    await new Promise((r) => server.once('listening', r))
    const port = (server.address() as import('node:net').AddressInfo).port
    const real = globalThis.fetch
    vi.stubGlobal('fetch', (url: string, init?: RequestInit) => real(`http://127.0.0.1:${port}${url}`, init))
    const t0 = Date.now()
    const e = await api.step('d1', 'time', { hours_per_week: 6, session_minutes: 30, learn_by: [] }).catch((x: unknown) => x)
    const took = Date.now() - t0
    held.forEach((s) => s.destroy())
    server.close()
    console.info(`[hang] gave up after ${took} ms: ${(e as Error).message}`)
    expect((e as ApiError).status).toBe(0)
    expect(took).toBeGreaterThanOrEqual(TIMEOUT_MS - 50)
    expect(took).toBeLessThan(TIMEOUT_MS + 1500)
  }, 15000)
})
