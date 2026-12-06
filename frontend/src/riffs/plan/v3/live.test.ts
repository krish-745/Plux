import { afterEach, describe, expect, it } from 'vitest'
import { liveDays, liveTerms, liveVersions, logDate } from './live'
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

  it('names a day kept free from its own busy, else from the calendar’s busy list', () => {
    const raw = { days: [
      { on: '2026-10-24', d: 'Sat', date: '24', label: null, busy: null, sessions: [] },
      { on: '2026-10-25', d: 'Sun', date: '25', label: null, busy: { label: 'demo day', minutes_free: 30 }, sessions: [] },
      { on: '2026-10-26', d: 'Mon', date: '26', label: null, busy: 'Classes 9 to 5', sessions: [] },
    ] }
    const [sat, sun, mon] = liveDays(raw as never, [{ on: '2026-10-24', label: 'hackathon', minutes_free: 0 }])
    expect(sat!.kept).toEqual({ label: 'Hackathon', free: 0 })
    expect(sun!.kept).toEqual({ label: 'Demo day', free: 30 })
    expect(mon!.kept).toBeUndefined()
    expect(mon!.busy).toBe('Classes 9 to 5')
    const [own] = liveDays({ days: [{ on: '2026-10-24', d: 'Sat', date: '24', label: { word: 'Hackathon', kind: 'event' }, busy: 'Classes 9 to 5', kept_free: { label: 'hackathon', word: 'Hackathon', minutes_free: 0 }, sessions: [] }] } as never)
    expect(own).toMatchObject({ label: { word: 'Hackathon' }, busy: 'Classes 9 to 5', kept: { label: 'Hackathon', free: 0 } })
  })

  it('rolls the week from today: today first, then the six days after it, past days moved on a week', () => {
    const wk = ['2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05', '2026-12-06']
    const names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Today']
    const raw = wk.map((on, i) => ({ on, d: names[i]!, date: i === 6 ? 'Sun 6' : on.slice(8).replace(/^0/, ''), label: i === 2 ? { word: 'Fest', kind: 'event' as const } : null, busy: i === 1 ? 'Classes 9 to 5' : null,
      sessions: i === 6 ? [{ id: 'blk-a', t: 'Heaps', course: 'Goal', m: 20, kind: 'new' as const }] : [] }))
    const d = liveDays({ today: '2026-12-06', days: raw })
    expect(d.map((x) => `${x.d} ${x.date}`)).toEqual(['Today Sun 6', 'Mon 7', 'Tue 8', 'Wed 9', 'Thu 10', 'Fri 11', 'Sat 12'])
    expect(d[0]!.sessions[0]!.t).toBe('Heaps')
    expect(d.slice(1).every((x) => x.ahead && !x.sessions.length && !x.label)).toBe(true) // last week's fest doesn't carry over
    expect(d[2]!.busy).toBe('Classes 9 to 5') // the timetable repeats
    expect(liveDays({ days: raw.slice(6).concat([]) }).map((x) => x.d)).toEqual(['Today']) // today already first: unchanged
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

  it('draws a first plan as what it holds, and log days as dates on the student’s calendar', () => {
    const at = logDate('2026-10-21', 3)
    const [first, goal] = liveVersions([
      { version: 1, day: null, origin: 'system', kind: 'init', what: 'Your first plan', effects: ['2 courses added: Dynamics (MEX05), Thermodynamics (MEX12)', '42 steps added to your week'],
        change: { initial: true, named: { added: [{ id: 'MEX05', name: 'Dynamics' }, { id: 'MEX12', name: 'Thermodynamics' }] } } },
      { version: 2, day: 4.2, origin: 'admin', kind: 'change_goal', what: 'Goal: AI engineer', change: { named: { removed: [{ name: 'Dynamics' }] } } },
    ], at)
    expect(first).toMatchObject({ when: 'At the start', moved: [], slipped: ['42 steps added to your week'], first: [{ id: 'MEX05', name: 'Dynamics' }, { id: 'MEX12', name: 'Thermodynamics' }] })
    expect(goal).toMatchObject({ when: 'Thu 22 Oct', moved: [{ t: 'Dynamics', kind: 'removed' }] })
    expect(goal!.first).toBeUndefined()
    expect(liveVersions([{ version: 1, day: 0, kind: 'init', change: { initial: true } }], at)[0]!.when).toBe('Sun 18 Oct')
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

describe('plan v3 live card trail', () => {
  const topics = [
    { topic: 'mental', name: 'Mental arithmetic', state: 'proven' as const, card: 'q_mental_arithmetic', evidence_source: 'from your diagnostic, 1 Nov 2026' },
    { topic: 'rec', name: 'Recursion basics', state: 'you_said_so' as const, card: 'recursion', evidence_source: 'you said', claim_level: 'intermediate' },
    { topic: 'mat', name: 'Matrix operations', state: 'not_started' as const, card: 'linear_algebra', progress: { checks: 1, checks_needed: 3 } },
    { topic: 'eig', name: 'Eigenvalues', state: 'not_started' as const, card: 'linear_algebra' },
    { topic: 'gibbs', name: 'Gibbs phase rule', state: 'not_started' as const, card: null },
  ]
  const blocks = [{ topic: 'gibbs', minutes: 17 }, { topic: 'mat', topic_name: 'Matrix operations', minutes: 6 }, { topic: 'eig', minutes: 10 }]
  it('here is /today\'s step (a task card when its topic feeds no card); held cards behind; outside steps woven in by their card', async () => {
    const { liveCardTrail } = await import('./live')
    const { cards, here } = liveCardTrail(blocks, topics, undefined, { topic: 'gibbs', topic_name: 'Gibbs phase rule', minutes: 17 },
      [{ area: 'Customer interviews', name: 'Running an interview', skill: 'fnd_x' }])
    expect(cards.map((c) => [c.card ?? c.task, c.state])).toEqual([
      ['q_mental_arithmetic', 'proven'], ['recursion', 'you_said_so'], ['step', 'not_started'], ['customer_interviews', 'not_started'], ['linear_algebra', 'not_started'],
    ])
    expect(here).toBe(2)
    expect(cards[2]).toMatchObject({ t: 'Gibbs phase rule', minutes: 17 })
    expect(cards[3]).toMatchObject({ t: 'Customer interviews', topic: 'Running an interview' })
    expect(cards[1]!.evidence).toBe('You said intermediate')
  })
  it('a carded step is drawn as its skill card, with its checks', async () => {
    const { liveCardTrail } = await import('./live')
    const { cards, here } = liveCardTrail(blocks, topics, undefined, { topic: 'mat', topic_name: 'Matrix operations', minutes: 6 })
    expect(cards[here]).toMatchObject({ card: 'linear_algebra', t: 'Linear algebra', topic: 'Matrix operations', checks: [1, 3] })
  })
})

describe('liveSetDeck (Every card)', () => {
  it('one face per skill card with its topics counted; card-less topics grouped by course under a task face', async () => {
    const { liveSetDeck } = await import('./live')
    const topics = [
      { topic: 'a1', name: 'Arrays intro', state: 'proven' as const, card: 'arrays', for_goal: true },
      { topic: 'a2', name: 'Two pointers', state: 'not_started' as const, card: 'arrays', for_goal: true },
      { topic: 't1', name: 'Entropy', state: 'not_started' as const, card: null },
      { topic: 't2', name: 'Carnot cycle', state: 'you_said_so' as const, card: null },
      { topic: 'x1', name: 'Loose end', state: 'not_started' as const, card: null },
    ]
    const d = liveSetDeck(topics, [{ name: 'Thermodynamics', feeds: ['Entropy', 'Carnot cycle'] }])
    expect(d.cards).toBe(1)
    expect(d.proven).toBe(1)
    expect(d.loose).toBe(3)
    expect(d.faces.find((f) => f.card === 'arrays')).toMatchObject({ n: 2, proven: 1, forGoal: true })
    expect(d.faces.find((f) => f.t === 'Thermodynamics')).toMatchObject({ task: 'recap', n: 2, state: 'you_said_so' })
    expect(d.faces.find((f) => f.t === 'Other topics')).toMatchObject({ task: 'recap', n: 1 })
  })
})
