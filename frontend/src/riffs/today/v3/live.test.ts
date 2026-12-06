import { describe, expect, it } from 'vitest'
import { byTopic, adaptDeck, adaptPacks, adaptTodos, todoTitle, dayLabels, liveExams, liveStep, noStepWords, proofWeek, stepLine, weekCards, weekPlan, withCalendarWeek, withKept, type RawDays } from './live'

describe('Today v3 live adapters', () => {
  it('says where the student is on the step, never its title or reason again', () => {
    const fresh = { topic: 'matrix_operations', topic_name: 'Matrix operations', reason: 'BRIDGE_VERIFY', why: 'You’ve done a course on this.', minutes: 6, assessed: 3, checks_left: 3 }
    expect(stepLine(fresh)).toBe('First check on this one. Get tonight’s 3 questions right and it’s proven.')
    expect(stepLine({ ...fresh, assessed: 1, checks_left: 2 })).toBe('You’ve taken 1 of its 3 checks. Tonight asks 1 more question.')
    const gap = { topic: 'ai_applications', reason: 'GOAL_GAP', minutes: 12, assessed: 2 }
    expect(stepLine(gap, { changes: [{ version: 15, trigger_words: 'an admin made an edit', inserted: ['ai_applications'] }] })).toBe('New in your plan at version 15, after an admin made an edit. 12 minutes, then 2 questions to show it.')
    expect(stepLine({ topic: 'x' })).toBe('')
    expect(liveStep({ step: fresh })?.line).not.toContain('Matrix operations')
  })

  it('reads the step from the planner, and nothing when none is open', () => {
    expect(liveStep({ step: { topic: 'bst', topic_name: 'Search trees', reason_words: 'next in your courses', why: 'It comes next.', minutes: 20 } })).toMatchObject({ title: 'Search trees', rule: 'Next in your courses', min: 20 })
    expect(liveStep({ step: null })).toBeNull()
    expect(noStepWords({ holiday_off: true })).toMatch(/holiday/)
  })

  it('draws only multiple-choice deck cards, with the server’s answers kept for the server', () => {
    const d = adaptDeck({ day: 3, cards: [
      { question_id: 'q1', topic: 't1', topic_name: 'Recursion', kind: 'recall', format: 'mcq', text: 'f(3)?', options: ['3', '6'] },
      { question_id: 'q2', topic: 't2', kind: 'practice', format: 'numeric', text: 'x?' },
      { question_id: 'q3', topic: 't3', kind: 'chocolate', format: 'mcq', text: 'hard?', options: ['a'] },
    ], results: [{ question_id: 'q1', correct: true }] })
    expect(d.cards.map((c) => c.id)).toEqual(['dk-q1', 'dk-q3'])
    expect(d.cards[0]!.q!.options.at(-1)).toBe('Don’t know')
    expect(d.cards[0]!.q!.right).toBe('')
    expect(d.cards[1]!.optional).toBe(true)
    expect(d.answered).toEqual({ 'dk-q1': 'right' })
    expect(d.day).toBe(3)
    expect(adaptDeck({}).cards).toEqual([])
  })

  it('shows to-dos only when the list is ready', () => {
    expect(adaptTodos({ status: 'disabled' })).toEqual([])
    const t = adaptTodos({ status: 'ready', coming_up: [{ id: 7, status: 'accepted', action: 'Read chapter 6', minutes: 20, by: '2026-12-10', why: { goal: 'Backend engineer', card: 'Trees' }, source: { citation: 'Open Data Structures' } }] })
    expect(t[0]).toMatchObject({ id: 'td-7', liveId: 7, liveStatus: 'accepted', t: 'Read chapter 6', when: 'By Thu 10 Dec' })
  })

  it('turns packs, week days and exams into what the screen draws', () => {
    expect(adaptPacks({ packs: [{ tier: 'bronze', word: 'Bronze', every: 'x', have: 1, need: 2, ready: false, contents: ['a'] }] })[0]).toMatchObject({ tier: 'bronze', have: 1 })
    const days: RawDays = { today: '2026-12-04', days: [
      { on: '2026-12-03', d: 'Thu', date: '3', label: null, sessions: [{ id: 'a', t: 'Heaps', kind: 'new', m: 20 }] },
      { on: '2026-12-04', d: 'Today', date: 'Fri 4', label: null, sessions: [] },
      { on: '2026-12-05', d: 'Sat', date: '5', label: { word: 'Fest', kind: 'event' }, sessions: [] },
    ] }
    const w = weekCards(days)
    expect(w.todayIdx).toBe(4) // Friday, by weekday
    expect(w.cards.map((c) => c.day)).toEqual(['Thu', 'Sat'])
    expect([w.behind.map((c) => c.day), w.ahead.map((c) => c.day)]).toEqual([['Thu'], ['Sat']])
    expect(w.cards[1]!.title).toBe('Fest')
    expect(dayLabels(days)).toEqual({ 5: { word: 'Fest', kind: 'event' } })
    // a rolling week: today is Sunday, the days after it are next week's, in date order, and their labels stay off this week's strip
    const roll: RawDays = { today: '2026-12-06', days: [
      { on: '2026-12-06', d: 'Today', date: 'Sun 6', label: null, sessions: [] },
      { on: '2026-12-07', d: 'Mon', date: '7', label: { word: 'Quiz', kind: 'exam' }, sessions: [{ id: 'b', t: 'Graphs', kind: 'review', m: 10 }] },
      { on: '2026-12-08', d: 'Tue', date: '8', label: null, sessions: [] },
    ] }
    const r = weekCards(roll)
    expect([r.todayIdx, r.behind.length, r.ahead.map((c) => c.day)]).toEqual([6, 0, ['Mon', 'Tue']])
    expect(dayLabels(roll)).toEqual({})
    const e = liveExams({ today: '2026-12-04', exams: [{ id: 'b', exam_date: '2026-12-14', course_id: 'CS 210' }, { id: 'a', exam_date: '2026-12-07', course_id: 'CS 201' }, { id: 'old', exam_date: '2026-11-01', course_id: 'X' }] })
    expect(e.map((x) => [x.course, x.inDays])).toEqual([['CS 201', 3], ['CS 210', 10]])
  })

  it('counts this week’s proof days from the heatmap, by weekday', () => {
    expect(proofWeek({ heatmap: [{ day: 10, checks: 2 }, { day: 11, checks: 0 }, { day: 12, checks: 1 }, { day: 5, checks: 3 }] }, 12, 4)).toEqual([2, 4])
  })

  it('keeps this calendar week\u2019s holidays before today on the strip and the nothing-placed row when the plan rolls from today', () => {
    const days: RawDays = { today: '2026-10-21', minutes: 30, days: [
      { on: '2026-10-21', d: 'Today', date: 'Wed 21', label: null, sessions: [{ id: 'a', t: 'Graphs', kind: 'new', m: 30 }] },
      { on: '2026-10-26', d: 'Mon', date: '26', label: { word: 'Quiz', kind: 'exam' }, sessions: [] },
    ] }
    const cal = { today: '2026-10-21', days: [
      { on: '2026-10-19', holiday: { name: 'Holiday' }, events: [] }, { on: '2026-10-20', holiday: { name: 'Holiday' }, events: [] },
      { on: '2026-10-21', holiday: null, events: [] },
    ] }
    const merged = withCalendarWeek(days, cal)
    expect(dayLabels(merged)).toEqual({ 0: { word: 'Holiday', kind: 'holiday' }, 1: { word: 'Holiday', kind: 'holiday' } }) // next Monday's quiz stays off this week's strip
    const p = weekPlan(merged)
    expect(p.off.map((d) => d.day)).toEqual(['Mon 19', 'Tue 20', 'Mon 26'])
    expect([p.sessions, p.minutes]).toEqual([1, 30])
    expect(withCalendarWeek(days, undefined)).toBe(days)
  })
})

describe('todoTitle: the minutes are said once, in the meta', () => {
  it('drops a trailing time from the route action', () => {
    expect(todoTitle('Read: Class Five, Iterating, about 10 minutes')).toBe('Read: Class Five, Iterating')
    expect(todoTitle('Watch the sorting lecture (about 25 min)')).toBe('Watch the sorting lecture')
    expect(todoTitle('Join the coding club')).toBe('Join the coding club')
  })
})

describe('weekCards fills the wheel loop from the plan, so the fan has no hole', () => {
  const day = (on: string, n: number) => ({ on, sessions: Array.from({ length: n }, (_, i) => ({ id: `${on}-${i}`, kind: 'new', t: `Topic ${on} ${i}`, card: `t_${on}_${i}` })) })
  const raw = { today: '2026-10-21', days: [day('2026-10-19', 0), day('2026-10-20', 0), day('2026-10-21', 2), day('2026-10-22', 1), day('2026-10-23', 4), day('2026-10-24', 4), day('2026-10-25', 1)] } as unknown as RawDays
  it('keeps two a day when that is enough; two days off in a row are one card', () => {
    const { cards } = weekCards(raw)
    expect(cards).toHaveLength(1 + 1 + 2 + 2 + 1)
    expect(cards[0]).toMatchObject({ day: 'Mon', title: 'Free · Mon and Tue' })
  })
  it('takes more real sessions, a day at a time, up to the loop size', () => {
    const { cards } = weekCards(raw, 10)
    expect(cards).toHaveLength(10)
    expect(new Set(cards.map((c) => c.id)).size).toBe(10)
    expect(cards.map((c) => c.day)).toEqual(['Mon', 'Thu', 'Fri', 'Fri', 'Fri', 'Fri', 'Sat', 'Sat', 'Sat', 'Sun'])
  })
  it('never makes up a session the plan does not have', () => expect(weekCards(raw, 40).cards).toHaveLength(1 + 1 + 4 + 4 + 1))
})

describe('weekCards: one face per thing', () => {
  const s = (id: string, card: string) => ({ id, kind: 'review', t: card.replace(/_/g, ' '), m: 10, card })
  const raw = { today: '2026-10-21', days: [
    { on: '2026-10-21', sessions: [s('a', 'deque')] },
    { on: '2026-10-22', sessions: [s('b', 'huffman'), s('c', 'deque')] },
    { on: '2026-10-24', sessions: [s('d', 'huffman'), s('e', 'heaps')] },
  ] } as unknown as RawDays
  it('a topic planned on two days is one card that names both days', () => {
    const { cards } = weekCards(raw)
    expect(cards.filter((c) => c.topic === 'huffman')).toHaveLength(1)
    expect(cards.find((c) => c.topic === 'huffman')?.days).toEqual(['Thu', 'Sat'])
  })
  it('a topic already in today’s deck is not drawn again', () => {
    expect(weekCards(raw, 0, new Set(['deque'])).cards.map((c) => c.topic)).toEqual(['huffman', 'heaps'])
  })
})

describe('byTopic: two deck questions on one topic are one face', () => {
  const deck = [{ id: 'q1', topic: 'huffman' }, { id: 'q2', topic: 'deque' }, { id: 'q3', topic: 'huffman' }]
  it('groups in dealt order and counts the questions', () => {
    const g = byTopic(deck, 'step', () => false)
    expect(g.map((x) => [x.card.id, x.all.length])).toEqual([['q1', 2], ['q2', 1]])
  })
  it('stands for the picked question, else the next open one', () => {
    expect(byTopic(deck, 'q3', () => false)[0]!.card.id).toBe('q3')
    expect(byTopic(deck, 'step', (id) => id === 'q1')[0]!.card.id).toBe('q3')
  })
})

describe('a day kept free in the week', () => {
  it('reads as its label, like a holiday, and a labelled day keeps its own word', () => {
    const raw = { today: '2026-10-21', days: [
      { on: '2026-10-21', d: 'Today', date: '21', label: null, sessions: [] },
      { on: '2026-10-24', d: 'Sat', date: '24', label: null, sessions: [] },
      { on: '2026-10-26', d: 'Mon', date: '26', label: { word: 'Holiday', kind: 'holiday' as const }, sessions: [] },
    ] } as RawDays
    const w = withKept(raw, [{ on: '2026-10-24', label: 'hackathon', minutes_free: 0 }, { on: '2026-10-26', label: 'fest' }])!
    expect(w.days!.map((d) => d.label?.word ?? null)).toEqual([null, 'Hackathon', 'Holiday'])
    expect(weekCards(w).cards.some((c) => c.title.startsWith('Hackathon'))).toBe(true)
    expect(dayLabels(w)[5]).toEqual({ word: 'Hackathon', kind: 'event' }) // keyed by weekday: Sat
  })
})
