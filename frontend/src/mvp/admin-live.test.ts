import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/api/client'
import { errorText, isOff, newestFirst, recentCalls, rowStats, startScenario, type Call } from './adminApi'
import { clearOne, resetBackend } from './AdminLive'

type Route = (url: string, init?: RequestInit) => Response
const stub = (route: Route) => {
  const f = vi.fn((url: string, init?: RequestInit) => Promise.resolve(route(url, init)))
  vi.stubGlobal('fetch', f)
  return f
}
afterEach(() => vi.unstubAllGlobals())

const call = (id: number): Call => ({ id, call_type: 'x', model: 'm', ok: true, latency_ms: 1, input_tokens: 1, output_tokens: 1, cost_usd: 0 })

describe('admin live calls', () => {
  it('C47: asks for the calls after (last id − 30) and shows them newest first', async () => {
    const f = stub((url) => (url === '/api/admin/lab/last-call' ? Response.json({ id: 100 }) : Response.json([call(71), call(72), call(100)])))
    const rows = await recentCalls(30)
    expect(f.mock.calls[1]?.[0]).toBe('/api/admin/lab/calls?after=70&limit=30')
    expect(rows.map((r) => r.id)).toEqual([100, 72, 71])
    expect(newestFirst([call(1), call(3), call(2)]).map((r) => r.id)).toEqual([3, 2, 1])
  })
  it('C47: no calls yet means an empty list, without asking for the oldest', async () => {
    const f = stub(() => Response.json({ id: 0 }))
    expect(await recentCalls()).toEqual([])
    expect(f).toHaveBeenCalledTimes(1)
  })
  it('a live row reads readiness and plan changes, and shows no % without a topic map', async () => {
    stub((url) => (url.includes('/lab/readiness') ? Response.json({ proven_share: 0.236, has_topic_map: true }) : Response.json({ counts: { changes: 3 }, version: 4 })))
    expect(await rowStats('U1')).toEqual({ readiness: 24, changes: 3 })
    stub((url) => (url.includes('/lab/readiness') ? Response.json({ proven_share: 0, has_topic_map: false }) : Response.json({ counts: { changes: 0 } })))
    expect(await rowStats('U1')).toEqual({ readiness: null, changes: 0 })
  })
  it('the time machine always names one student (the route defaults to the whole cohort)', async () => {
    const f = stub(() => Response.json({ id: 'sc1', state: 'running', day: 0, days: 2 }))
    await startScenario('U9', 'steady', 2)
    expect(JSON.parse(f.mock.calls[0]?.[1]?.body as string)).toEqual({ students: ['U9'], persona: 'steady', days: 2 })
    await expect(startScenario('', 'steady', 2)).rejects.toThrow()
    expect(f).toHaveBeenCalledTimes(1)
  })
  it('an error says what the backend answered, and "off" when nothing did', () => {
    // the Next dev proxy answers a down uvicorn with a plain-text 500; an uncaught crash looks the same
    expect(errorText(new ApiError(500, '/x', 'Internal Server Error'))).toBe('Backend off or crashed, so this part is empty.')
    expect(isOff(new ApiError(500, '/x', 'Internal Server Error'))).toBe(true)
    expect(errorText(new ApiError(500, '/x', JSON.stringify({ detail: 'db locked' })))).toBe('The backend answered 500: db locked')
    expect(errorText(new ApiError(422, '/x', JSON.stringify({ detail: 'unknown persona z' })))).toBe('The backend answered 422: unknown persona z')
    expect(errorText(new ApiError(503, '/x', ''))).toMatch(/^Backend off or crashed/)
    expect(errorText(new TypeError('fetch failed'))).toMatch(/^Backend off or crashed/)
  })
})

describe('admin writes on a non-2xx', () => {
  it('Clear throws the refusal instead of claiming it cleared', async () => {
    stub(() => new Response(JSON.stringify({ detail: 'nope' }), { status: 409 }))
    await expect(clearOne('q1')).rejects.toThrow('Couldn’t clear q1. The backend answered 409: nope')
    stub(() => Response.json({ ok: false }))
    await expect(clearOne('q1')).rejects.toThrow(/didn’t/)
    stub(() => Response.json({ ok: true, cleared_for: ['s1'] }))
    expect(await clearOne('q1')).toBe('Cleared q1')
  })
  it('Reset says the backend did not reset when it refused', async () => {
    stub(() => new Response(JSON.stringify({ detail: 'locked' }), { status: 500 }))
    expect(await resetBackend()).toEqual({ ok: false, line: 'The backend did not reset. The backend answered 500: locked' })
    stub(() => new Response('Internal Server Error', { status: 500 }))
    expect((await resetBackend()).line).toBe('The backend did not reset. Backend off or crashed, so this part is empty.')
    stub(() => Response.json({ ok: true }))
    expect((await resetBackend()).ok).toBe(true)
  })
})

describe('course changes go to the course’s own graph', () => {
  it('reads the graph and sends the edit there; an unknown graph leaves the set alone', async () => {
    const { courseGraph, inGraph, history } = await import('./courseChangesApi')
    const f = stub((url) => (url.startsWith('/api/admin/lab/course-topics') ? Response.json({ code: 'CSX02', graph: 'common', topics: [] }) : Response.json([])))
    expect(await courseGraph('CSX02')).toBe('common')
    const set = { graph: 'cs', title: 'Edit course CSX02', ops: [{ op: 'set_course', id: 'CSX02', credits: 3 }] }
    expect(inGraph(set, 'common').graph).toBe('common')
    expect(inGraph(set, null)).toBe(set)
    await history()
    expect(f.mock.calls.at(-1)?.[0]).toBe('/api/admin/course-changes')
  })
})
