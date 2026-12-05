import { afterEach, describe, expect, it, vi } from 'vitest'
import { adaptDays, adaptLog, adaptRecord, kindOf, adaptPast, adaptSemester, currentTopic, leftOut, objectTo, putBack, type LivePlan, type PlanLogEntry, type WeekResponse } from './api'
import { decidePutBack, plan, setCgpa, terms, versions, writeLog } from './state'

const entry = (o: Partial<PlanLogEntry> & { version: number }): PlanLogEntry => ({ origin: 'student_ui', who: 'You', what: 'Goal changed', status: 'applied', can_put_back: false, ...o })
const log = (entries: PlanLogEntry[], live = true) => ({ live, entries })
const res = (status: number, body: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => body, text: async () => JSON.stringify(body) })

afterEach(() => { vi.unstubAllGlobals(); plan.live = null; plan.pending = {} })

describe('plan-log → Version cards (C30)', () => {
  it('maps entries oldest first, with the entry’s own put-back rights; unknown origins read as Plux', () => {
    const vs = adaptLog([entry({ version: 2, can_put_back: true, origin: 'mystery', day: 3.4 }), entry({ version: 1, origin: 'system', who: 'First plan', why_not: 'Your first plan.' })])
    expect(vs.map((v) => v.v)).toEqual([1, 2])
    expect(vs[0]).toMatchObject({ by: 'Plux', source: 'First plan', canPutBack: false, whyNot: 'Your first plan.', when: '', live: true })
    expect(vs[1]).toMatchObject({ by: 'Plux', canPutBack: true, when: 'Day 3' })
  })
  it('versions() returns only the live entries when the log is live: no sample version, no local move', () => {
    plan.live = { log: { versions: adaptLog([entry({ version: 1 })]) } } as never
    expect(versions().map((v) => v.v)).toEqual([1])
  })
})

describe('"You’re at" (C31)', () => {
  it('uses today’s step, then the week’s first block, never the model', () => {
    expect(currentTopic({ step: { topic: 'bfs', topic_name: 'BFS' } }, { blocks: [{ topic_name: 'Heaps' }] })).toBe('BFS')
    expect(currentTopic({ step: null }, { blocks: [{ topic_name: 'Heaps' }] })).toBe('Heaps')
    expect(currentTopic({ step: null }, { blocks: [] })).toBeNull()
  })
})

describe('week days', () => {
  const cal = (extra: Partial<NonNullable<WeekResponse['calendar']>> = {}): WeekResponse['calendar'] => ({
    today: '2026-12-05',
    days: ['2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05', '2026-12-06'].map((on) => ({ on, vacation: on > '2026-11-30', assessments: on >= '2026-12-05' ? [{ id: 'x', start: '2026-12-05', end: '2026-12-06' }] : [] })),
    day_targets: ['2026-12-05', '2026-12-06'].map((on) => ({ on, minutes: 30 })), ...extra,
  })
  it('an empty live week keeps its seven real days and labels, with no sessions', () => {
    const ds = adaptDays({ calendar: cal(), blocks: [] })
    expect(ds).toHaveLength(7)
    expect(ds[5]).toMatchObject({ d: 'Today', label: { word: 'Exams', kind: 'exam' }, sessions: [] })
    expect(ds[1]!.label).toEqual({ word: 'Vacation', kind: 'holiday' })
    expect(ds.flatMap((d) => d.sessions)).toEqual([])
  })
  it('places blocks where the schedule put them, with a time', () => {
    const ds = adaptDays({ calendar: cal({ schedule: { status: 'scheduled', sessions: [{ topic: 'bfs', on: '2026-12-06', start_minute: 1140, end_minute: 1165 }] } }), blocks: [{ topic: 'bfs', topic_name: 'BFS', minutes: 25, reason: 'REVIEW' }] }, () => 'CSX06')
    expect(ds[6]!.sessions).toEqual([{ id: 'bfs@2026-12-06', t: 'BFS', course: 'CSX06', m: 25, kind: 'review', at: '7 pm' }])
  })
  it('without a schedule, fills days from today by their target minutes, no clock time', () => {
    const ds = adaptDays({ calendar: cal({ schedule: { status: 'availability_needed', sessions: [] } }), blocks: [{ topic: 'a', topic_name: 'A', minutes: 20 }, { topic: 'b', topic_name: 'B', minutes: 20 }] })
    expect(ds[5]!.sessions.map((s) => s.t)).toEqual(['A'])
    expect(ds[6]!.sessions.map((s) => s.t)).toEqual(['B'])
    expect(ds[6]!.sessions[0]!.at).toBeUndefined()
  })
  it('says what the week leaves out only from the route’s counts', () => {
    expect(leftOut({ deferred: ['a', 'b'], no_material_count: 0, outside: [], exam_week: true })).toEqual([{ icon: 'clock', t: 'Left for later', body: '2 topics wait for a later week, after the exams.' }])
    expect(leftOut({})).toEqual([])
  })
})

describe('semester and past weeks', () => {
  it('takes the current semester’s courses, each feed’s proof state from the model by name', () => {
    const s = adaptSemester({ semesters: [{ semester: 4, courses: [] }, { semester: 5, current: true, credits: 7, courses: [{ code: 'CSX06', name: 'Algorithm', credits: 4, compulsory: true, feeds: ['BFS'] }, { code: 'CBX02', name: 'Open', credits: 3, slot: 'IDE-II', feeds: [] }] }] }, { topics: [{ topic: 'bfs', name: 'BFS', state: 'proven' }] })
    expect(s).toMatchObject({ n: 5, credits: 7 })
    expect(s!.courses[0]).toMatchObject({ code: 'CSX06', kind: 'Compulsory', syllabus: true, topics: [{ t: 'BFS', state: 'proven', micro: [] }] })
    expect(s!.courses[1]).toMatchObject({ kind: 'Slot', syllabus: false })
    expect(adaptSemester({}, {})).toBeNull()
  })
  it('counts each finished week’s done steps', () => {
    expect(adaptPast({ weeks: [{ week: 2, version_from: 3, version_to: 5, blocks: [{ status: 'done' }, { status: 'missed' }] }] })).toEqual([{ week: 2, versions: 'v3 → v5', blocks: 2, done: 1 }])
    expect(adaptPast({ weeks: [] })).toEqual([])
  })
})

describe('put back and object (C32, C33): gated, awaited, and honest about the answer', () => {
  it('never posts for a sample log, a missing version, or an entry that can’t be put back', async () => {
    const f = vi.fn(); vi.stubGlobal('fetch', f)
    expect(await putBack(log([entry({ version: 2, can_put_back: true })], false), 2)).toBeNull()
    expect(await putBack(log([entry({ version: 2, can_put_back: true })]), 3)).toBeNull()
    expect(await putBack(log([entry({ version: 1, can_put_back: false })]), 1)).toBeNull()
    expect(await objectTo(log([entry({ version: 1 })]), 1, 'x')).toBeNull()
    expect(await objectTo(log([entry({ version: 2, can_put_back: true, objection: 'already' })]), 2, 'x')).toBeNull()
    expect(f).not.toHaveBeenCalled()
  })
  it('a 200 that only proposes is not "put back"', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => res(200, { status: 'proposed', id: 9 })))
    expect(await putBack(log([entry({ version: 2, can_put_back: true })]), 2)).toMatchObject({ ok: false, status: 'proposed' })
  })
  it('a 422 comes back as the backend’s words, and the screen state is left alone', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => res(422, { detail: 'Changed again later.' })))
    plan.live = { log: { live: true, entries: [entry({ version: 2, can_put_back: true })], versions: [] } } as never
    const before = plan.live
    const r = await writeLog('putBack', 2)
    expect(r).toEqual({ ok: false, status: 'error', error: 'Changed again later.' })
    expect(plan.live).toBe(before)
  })
  it('an applied put-back reloads the plan so the card shows the log’s new state', async () => {
    const f = vi.fn(async (url: string) => url.endsWith('/put-back') ? res(200, { status: 'applied', version: 3 })
      : url.includes('/plan-log') ? res(200, { entries: [entry({ version: 3 }), entry({ version: 2, status: 'put_back', reverted_by: 3 })], more: true })
      : res(200, {}))
    vi.stubGlobal('fetch', f)
    plan.live = { log: { live: true, entries: [entry({ version: 2, can_put_back: true })], versions: [] } } as never
    const r = await writeLog('putBack', 2)
    expect(r.ok).toBe(true)
    expect(f.mock.calls[0]![0]).toBe('/api/students/S028/plan-log/2/put-back')
    expect((plan.live as LivePlan | null)!.log.versions!.find((v) => v.v === 2)).toMatchObject({ status: 'put_back' })
  })
  it('object posts the note and only reports ok on {ok: true}', async () => {
    const f = vi.fn(async () => res(200, { ok: true })); vi.stubGlobal('fetch', f)
    expect(await objectTo(log([entry({ version: 2, evidence: true })]), 2, 'The order is wrong')).toMatchObject({ ok: true })
    expect(JSON.parse((f.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)).toEqual({ note: 'The order is wrong' })
  })
})

describe('review fixes', () => {
  it('(3) a block bigger than every day left goes on the last day, and the blocks after it still land', () => {
    const ds = adaptDays({
      calendar: { today: '2026-12-05', days: ['2026-12-04', '2026-12-05', '2026-12-06'].map((on) => ({ on })), day_targets: [{ on: '2026-12-05', minutes: 30 }, { on: '2026-12-06', minutes: 30 }], schedule: { status: 'availability_needed' } },
      blocks: [{ topic: 'a', topic_name: 'A', minutes: 20 }, { topic: 'big', topic_name: 'Big', minutes: 90 }, { topic: 'c', topic_name: 'C', minutes: 5 }],
    })
    expect(ds.flatMap((d) => d.sessions.map((s) => s.t))).toEqual(['A', 'Big', 'C'])
    expect(ds[2]!.sessions.map((s) => s.t)).toEqual(['Big', 'C'])
  })
  it('(2) a put-back that comes back "proposed" is remembered, reloads the plan, and its yes goes to that proposal', async () => {
    const calls: string[] = []
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      calls.push(url)
      if (url.endsWith('/put-back')) return res(200, { status: 'proposed', id: 7 })
      if (url.endsWith('/proposals/7/approve')) return res(200, { status: 'applied', version: 3 })
      if (url.includes('/plan-log')) return res(200, { entries: [entry({ version: 2, can_put_back: true })], more: false })
      return res(200, {})
    }))
    plan.live = { log: { live: true, entries: [entry({ version: 2, can_put_back: true })], versions: [] } } as never
    const r = await writeLog('putBack', 2)
    expect(r).toMatchObject({ ok: false, status: 'proposed', proposal: 7 })
    expect(plan.pending[2]).toBe(7)
    expect(calls.some((u) => u.endsWith('/plan-log'))).toBe(true) // reloaded
    const d = await decidePutBack(2, true)
    expect(d.ok).toBe(true)
    expect(calls).toContain('/api/students/S028/proposals/7/approve')
    expect(plan.pending[2]).toBeUndefined()
  })
  it('(2) nothing is sent for a version with no waiting proposal', async () => {
    const f = vi.fn(); vi.stubGlobal('fetch', f)
    expect(await decidePutBack(5, true)).toMatchObject({ ok: false, status: 'not_pending' })
    expect(f).not.toHaveBeenCalled()
  })
  it('block kinds come from the planner’s reason codes; an exam week is all revision', () => {
    expect([kindOf('REVIEW'), kindOf('BRIDGE_VERIFY'), kindOf('GOAL_GAP'), kindOf('REMEDIATION'), kindOf('X'), kindOf('GOAL_GAP', true)]).toEqual(['review', 'review', 'new', 'practice', 'practice', 'revision'])
  })
  it('(4) the record gives done terms: credit-weighted SPI, the route’s credits', () => {
    const r = adaptRecord({ records: [{ term: 1, course_code: 'A', credits: 4, grade: 8, grade_scale: 10 }, { term: 1, course_code: 'B', credits: 2, grade: 5 }, { term: 2, course_code: 'C', credits: 3, grade: null }], credits_done_by_term: { '1': 6, '2': 3 } })
    expect(r.done).toBe(9)
    expect(r.terms.map((t) => [t.n, t.spi, t.credits])).toEqual([['Sem 1', 7, 6], ['Sem 2', null, 3]])
    expect(adaptRecord({ records: [], credits_done_by_term: {} })).toEqual({ terms: [], done: 0 })
  })
  it('(4) terms: record’s done terms before now, the semester route for now and ahead', () => {
    plan.live = { record: adaptRecord({ records: [{ term: 1, course_code: 'A', credits: 4, grade: 8 }], credits_done_by_term: { '1': 4 } }),
      semester: { n: 2, credits: 0, courses: [], terms: [{ n: 2, current: true, credits: 20, courses: [] }, { n: 3, current: false, credits: 21, courses: [] }] } } as never
    expect(terms().map((t) => `${t.n} ${t.state} ${t.spi ?? '-'} ${t.credits}`)).toEqual(['Sem 1 done 8 4', 'Sem 2 now - 20', 'Sem 3 ahead - 21'])
  })
  it('(4) a live CGPA save posts /profile and changes the screen only on success; a blocked 200 is an error', async () => {
    plan.live = { cgpa: null } as never
    plan.cgpa = null
    vi.stubGlobal('fetch', vi.fn(async () => res(200, { error: 'blocked', detail: { rule_text: 'No.' } })))
    expect(await setCgpa(7.5)).toMatchObject({ ok: false, error: 'No.' })
    expect(plan.cgpa).toBeNull()
    vi.stubGlobal('fetch', vi.fn(async () => res(422, { detail: 'bad' })))
    expect(await setCgpa(7.5)).toMatchObject({ ok: false, error: 'bad' })
    expect(plan.cgpa).toBeNull()
  })
})
