import { afterEach, describe, expect, it } from 'vitest'
import { liveDays, liveTerms, liveVersions } from './live'
import { applyLive, days, plan, runwayOf, versions } from './state'
import { DAYS } from './data'
import type { LivePlan } from './api'

const live = (over: Partial<LivePlan>): LivePlan => ({
  week: { live: true, days: DAYS, blocks: [], noMaterial: 0, deferred: [], outside: [] },
  semester: {}, past: {}, log: { entries: [], live: true }, model: { live: true, topic: null, topics: [] },
  days: { live: false }, degree: { live: false }, goals: { live: false }, today: { step: null, live: true }, proposals: { list: [], live: true }, exams: { list: [], live: true }, live: true,
  ...over,
} as unknown as LivePlan)

afterEach(() => { plan.live = null; plan.cgpa = 7.73 })

describe('Plan v3 live adapters', () => {
  it('keeps a free day free and maps sessions as the screen draws them', () => {
    const d = liveDays({ days: [{ on: '2026-12-04', d: 'Today', date: 'Fri 4', label: null, busy: null, sessions: [{ id: 'blk-a', t: 'Heaps', course: 'Goal', m: 20, kind: 'new' }] }, { on: '2026-12-05', d: 'Sat', date: '5', label: { word: 'Fest', kind: 'event' }, busy: 'Classes 9 am to 5 pm', sessions: [] }] })
    expect(d[0]!.sessions[0]!.t).toBe('Heaps')
    expect(d[1]).toMatchObject({ label: { word: 'Fest' }, busy: 'Classes 9 am to 5 pm', sessions: [] })
  })

  it('turns plan-log entries into version cards, oldest first, with the server’s put-back answer', () => {
    const v = liveVersions([
      { version: 3, day: 12.4, origin: 'professor', what: 'Weekly hours: 8 to 5', why: 'x', effects: ['1 step added to your week'], can_put_back: true, change: { named: { inserted: [{ name: 'Heaps' }] } } },
      { version: 2, day: 9, origin: 'evidence', what: 'Moved Graphs', can_put_back: false, why_not: 'This follows from your answers.', status: 'applied' },
    ])
    expect(v.map((x) => x.v)).toEqual([2, 3])
    expect(v[1]).toMatchObject({ by: 'Plux', when: 'Day 12', canPutBack: true, moved: [{ t: 'Heaps', kind: 'added' }], slipped: ['1 step added to your week'] })
    expect(v[0]).toMatchObject({ canPutBack: false, whyNot: 'This follows from your answers.' })
  })

  it('maps the degree’s terms', () => {
    expect(liveTerms({ terms: [{ n: 'Sem 1', term: 1, state: 'done', spi: 7.4, credits: 21, courses: [] }, { n: 'Sem 2', term: 2, state: 'now', spi: null, credits: 20, courses: [] }] }).map((t) => [t.n, t.spi])).toEqual([['Sem 1', 7.4], ['Sem 2', undefined]])
  })
})

describe('Plan v3 store with live answers', () => {
  it('shows the live week, and the sample only when the planner did not answer', () => {
    expect(days()).toHaveLength(7)
    applyLive(live({ days: { live: true, days: [{ on: '2026-12-04', d: 'Today', date: 'Fri 4', label: null, busy: null, sessions: [] }] } as never }))
    expect(days()).toHaveLength(1)
    expect(days()[0]!.sessions).toEqual([])
  })

  it('shows the plan-log as versions, even when it is empty', () => {
    expect(versions().length).toBeGreaterThan(0)
    applyLive(live({}))
    expect(versions()).toEqual([])
  })

  it('takes the CPI and credits from the record; an unknown CPI makes the plan ask', () => {
    applyLive(live({ degree: { live: true, cpi: 8, credits_done: 84, terms: [{ n: 'Sem 5', term: 5, state: 'now', spi: null, credits: 22, courses: [] }, { n: 'Sem 6', term: 6, state: 'ahead', spi: null, credits: 22, courses: [] }] } as never }))
    expect(plan.cgpa).toBe(8)
    expect(runwayOf()!.terms).toHaveLength(2)
    applyLive(live({ degree: { live: true, cpi: null, terms: [] } as never }))
    expect(plan.cgpa).toBeNull()
    expect(runwayOf()).toBeNull()
  })
})
