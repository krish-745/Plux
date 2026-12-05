import { afterEach, describe, expect, it, vi } from 'vitest'
import { addExam, adaptModelTopic, adaptWeek, approvePlanProposal, declinePlanProposal, deleteExam, liveEntry, loadPlan, objectTo, putBack, reloadPlan, saveCgpa, switchGoal, type PlanLogEntry } from './api'
import { plan } from './state'
import { DAYS } from './data'

const res = (status: number, body: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => body, text: async () => JSON.stringify(body) })
const entry = (o: Partial<PlanLogEntry> & { version: number }): PlanLogEntry => ({ what: 'Goal changed', status: 'applied', can_put_back: false, ...o })
const log = (entries: PlanLogEntry[], live = true) => ({ live, entries })
const calls = (f: ReturnType<typeof vi.fn>) => f.mock.calls as unknown as [string, RequestInit | undefined][]

afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); plan.live = null; plan.cgpa = 7.73 })

describe('week answer', () => {
  it('keeps live numbers only when the week answered; the sample days stay either way', () => {
    expect(adaptWeek({ minutes: 90, budget_minutes: 120, blocks: [{ topic: 'bfs' }], no_material_count: 2, deferred: ['a'] }, true)).toMatchObject({ live: true, days: DAYS, minutes: 90, budget_minutes: 120, noMaterial: 2, deferred: ['a'], outside: [] })
    const off = adaptWeek({ minutes: 90 }, false)
    expect(off.minutes).toBeUndefined()
    expect(off.blocks).toEqual([])
  })
})

describe('"You’re at"', () => {
  it('is the model’s first topic by its readable name, and null when the call failed', () => {
    expect(adaptModelTopic({ topics: [{ topic: 'bfs', name: 'BFS', state: 'proven' }] }, true)).toBe('BFS')
    expect(adaptModelTopic({ topics: [{ topic: 'bfs', state: 'proven' }] }, true)).toBe('bfs')
    expect(adaptModelTopic({ topics: [{ topic: 'bfs', state: 'proven' }] }, false)).toBeNull()
    expect(adaptModelTopic({ topics: [] }, true)).toBeNull()
  })
})

describe('loadPlan: every answer, live or sample', () => {
  it('reads the live week days, goals, degree, exams and proposals', async () => {
    const f = vi.fn(async (url: string) => {
      if (url.endsWith('/plan/days')) return res(200, { days: [{ on: '2026-12-05', d: 'Today', date: 'Sat 5', label: null, busy: null, sessions: [] }] })
      if (url.endsWith('/plan/degree')) return res(200, { cpi: 8, credits_done: 84, terms: [{ n: 'Sem 5', term: 5, state: 'now', spi: null, credits: 22, courses: [] }] })
      if (url.endsWith('/goals/overview')) return res(200, { goals: [{ id: 'sde', name: 'SDE', lead: true, own: true, ready: 40, proven: 2, of: 5, mapped: true, plan_mode: 'x' }] })
      if (url.includes('/api/calendar/student/')) return res(200, { today: '2026-12-05', exams: [{ id: 'e1', exam_date: '2026-12-10', course_id: 'CSX06' }] })
      if (url.endsWith('/proposals')) return res(200, [{ id: 7 }])
      if (url.endsWith('/model')) return res(200, { topics: [{ topic: 'bfs', name: 'BFS', state: 'proven' }] })
      if (url.endsWith('/today')) return res(200, { step: { topic_name: 'BFS' } })
      return res(200, {})
    })
    vi.stubGlobal('fetch', f)
    const p = await loadPlan()
    expect(p.days.live).toBe(true)
    expect(p.degree).toMatchObject({ live: true, cpi: 8 })
    expect(p.goals.live).toBe(true)
    expect(p.exams).toMatchObject({ live: true, today: '2026-12-05', list: [{ id: 'e1' }] })
    expect(p.proposals).toEqual({ list: [{ id: 7 }], live: true })
    expect(p.model.topic).toBe('BFS')
    expect(p.today.step).toMatchObject({ topic_name: 'BFS' })
    expect(p.live).toBe(true)
  })
  it('when nothing answers, every part is sample: not live, empty', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    vi.stubGlobal('fetch', vi.fn(async () => res(500, { detail: 'down' })))
    const p = await loadPlan()
    expect(p.live).toBe(false)
    expect([p.days.live, p.degree.live, p.goals.live, p.log.live, p.exams.live, p.proposals.live]).toEqual([false, false, false, false, false, false])
    expect(p.exams.list).toEqual([])
    expect(p.model.topic).toBeNull()
  })
  it('an empty days or goals answer is not live, so the screen keeps its sample', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => res(200, {})))
    const p = await loadPlan()
    expect([p.days.live, p.degree.live, p.goals.live]).toEqual([false, false, false])
  })
  it('reloadPlan puts the new answer in the store, taking the CPI from the record', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url: string) => url.endsWith('/plan/degree') ? res(200, { cpi: 8.2, terms: [] }) : res(200, {})))
    plan.live = null
    const p = await reloadPlan()
    expect(plan.live).toEqual(p)
    expect(plan.cgpa).toBe(8.2)
  })
})

describe('saveCgpa', () => {
  it('sample view: sets the page only', async () => {
    plan.live = null
    await expect(saveCgpa(8.1)).resolves.toBe('sample')
    expect(plan.cgpa).toBe(8.1)
  })
  it('live: posts to the record, re-reads the plan, and a blocked answer is a failure', async () => {
    const f = vi.fn(async (url: string, init?: RequestInit) => init?.method === 'POST' ? res(200, {}) : url.endsWith('/plan/degree') ? res(200, { cpi: 8.1, terms: [] }) : res(200, {}))
    vi.stubGlobal('fetch', f)
    plan.live = { live: true } as never
    await expect(saveCgpa(8.1)).resolves.toBe('saved')
    expect((f.mock.calls as unknown as [string][]).some(([u]) => u.endsWith('/profile'))).toBe(true)
    vi.stubGlobal('fetch', vi.fn(async () => res(200, { error: 'blocked' })))
    plan.live = { live: true } as never
    await expect(saveCgpa(9)).rejects.toThrow('blocked')
  })
})

describe('plan-log entries', () => {
  it('liveEntry finds a version only in a live log', () => {
    expect(liveEntry(log([entry({ version: 2 })]), 2)).toMatchObject({ version: 2 })
    expect(liveEntry(log([entry({ version: 2 })]), 3)).toBeUndefined()
    expect(liveEntry(log([entry({ version: 2 })], false), 2)).toBeUndefined()
    expect(liveEntry(null, 2)).toBeUndefined()
  })
})

describe('put back and object: gated on the live log', () => {
  it('never posts for a sample log, a missing version, or an entry that can’t be put back', () => {
    const f = vi.fn(); vi.stubGlobal('fetch', f)
    expect(putBack(log([entry({ version: 2, can_put_back: true })], false), 2)).toBeNull()
    expect(putBack(log([entry({ version: 2, can_put_back: true })]), 3)).toBeNull()
    expect(putBack(log([entry({ version: 1, can_put_back: false })]), 1)).toBeNull()
    expect(objectTo(log([entry({ version: 1 })], false), 1, 'x')).toBeNull()
    expect(objectTo(log([entry({ version: 1 })]), 2, 'x')).toBeNull()
    expect(f).not.toHaveBeenCalled()
  })
  it('puts back a live entry the backend says can be put back', async () => {
    const f = vi.fn(async () => res(200, { status: 'applied', version: 3 })); vi.stubGlobal('fetch', f)
    expect(await putBack(log([entry({ version: 2, can_put_back: true })]), 2)).toEqual({ status: 'applied', version: 3 })
    expect(calls(f)[0]![0]).toBe('/api/students/S028/plan-log/2/put-back')
    expect(calls(f)[0]![1]!.method).toBe('POST')
  })
  it('a 422 rejects, so the caller can say so and leave the screen alone', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => res(422, { detail: 'Changed again later.' })))
    plan.live = { log: log([entry({ version: 2, can_put_back: true })]) } as never
    const before = plan.live
    await expect(putBack(log([entry({ version: 2, can_put_back: true })]), 2)).rejects.toMatchObject({ status: 422 })
    expect(plan.live).toBe(before)
  })
  it('object posts the note for a live entry', async () => {
    const f = vi.fn(async () => res(200, { ok: true })); vi.stubGlobal('fetch', f)
    expect(await objectTo(log([entry({ version: 2 })]), 2, 'The order is wrong')).toEqual({ ok: true })
    expect(calls(f)[0]![0]).toBe('/api/students/S028/plan-log/2/object')
    expect(JSON.parse(calls(f)[0]![1]!.body as string)).toEqual({ note: 'The order is wrong' })
  })
})

describe('proposals, goals and exams', () => {
  it('approve and decline go to that proposal', async () => {
    const f = vi.fn(async () => res(200, { status: 'applied' })); vi.stubGlobal('fetch', f)
    await approvePlanProposal(7)
    await declinePlanProposal(8)
    expect(calls(f)[0]![0]).toBe('/api/students/S028/proposals/7/approve')
    expect(calls(f)[1]![0]).toBe('/api/students/S028/proposals/8/decline')
    expect(JSON.parse(calls(f)[1]![1]!.body as string)).toEqual({ reason: 'something_else' })
  })
  it('switchGoal posts the goal id, and a blocked goal rejects', async () => {
    const f = vi.fn(async () => res(200, { changed: true })); vi.stubGlobal('fetch', f)
    expect(await switchGoal('ds')).toEqual({ changed: true })
    expect(calls(f)[0]![0]).toBe('/api/students/S028/goal')
    expect(JSON.parse(calls(f)[0]![1]!.body as string)).toEqual({ goal_id: 'ds' })
    vi.stubGlobal('fetch', vi.fn(async () => res(422, { detail: 'blocked' })))
    await expect(switchGoal('ml')).rejects.toMatchObject({ status: 422 })
  })
  it('addExam posts the course and date; deleteExam sends DELETE', async () => {
    const f = vi.fn(async () => res(200, {})); vi.stubGlobal('fetch', f)
    await addExam('CSX06', '2026-12-10')
    await deleteExam('e1')
    expect(calls(f)[0]![0]).toBe('/api/calendar/student/S028/exams')
    expect(JSON.parse(calls(f)[0]![1]!.body as string)).toEqual({ exam_date: '2026-12-10', course_id: 'CSX06' })
    expect(calls(f)[1]![0]).toBe('/api/calendar/student/S028/exams/e1')
    expect(calls(f)[1]![1]!.method).toBe('DELETE')
  })
})
