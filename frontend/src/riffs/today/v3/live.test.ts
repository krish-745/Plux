import { describe, expect, it } from 'vitest'
import { adaptDeck, adaptPacks, adaptTodos, dayLabels, deckWords, liveExams, liveStep, noStepLink, noStepWords, proofWeek, weekCards, type RawDays } from './live'

describe('Today v3 live adapters', () => {
  it('reads the step from the planner, and nothing when none is open', () => {
    expect(liveStep({ step: { topic: 'bst', topic_name: 'Search trees', reason_words: 'next in your courses', why: 'It comes next.', minutes: 20 } })).toMatchObject({ title: 'Search trees', rule: 'Next in your courses', min: 20 })
    expect(liveStep({ step: null })).toBeNull()
    expect(noStepWords({ holiday_off: true })).toMatch(/holiday/)
  })

  it('says why no step is open, honestly: no plan, holiday, all done, unmapped goal, nothing planned', () => {
    const blocked = { error: 'blocked', detail: { blocked_by: 'plan_unavailable', rule_text: 'A plan is not available for this student yet.' } }
    expect(noStepWords(blocked)).toBe('A plan is not available for this student yet.')
    expect(noStepLink(blocked)).toBeNull()
    expect(noStepWords({ blocks_total: 4, blocks_open: 0 })).toMatch(/Every check/)
    // no blocks at all is not "all done"
    expect(noStepWords({ blocks_total: 0, blocks_open: 0 })).not.toMatch(/Every check/)
    const guidance = { blocks_total: 0, blocks_open: 0, coverage: { goal_scope: { plan_mode: 'guidance' } } }
    expect(noStepWords(guidance)).toBe('Nothing is mapped for your goal yet.')
    expect(noStepLink(guidance)).toEqual({ label: 'Open the Board', place: 'board' })
    expect(noStepLink({ ...guidance, coverage: { goal_scope: { plan_mode: 'outside' } } })).toEqual({ label: 'See your outside steps', place: 'map' })
    // an outside goal with course blocks, all done, is all done
    expect(noStepWords({ blocks_total: 2, blocks_open: 0, coverage: { goal_scope: { plan_mode: 'outside' } } })).toMatch(/Every check/)
    expect(noStepWords({ coverage: { missing: 'No study or outside activity fits this week with the available material.' } })).toMatch(/No study/)
  })

  it('names why the deck is empty', () => {
    expect(deckWords({ status: 'insufficient_cards', reason: 'too_few_graded_questions' })).toBe('Not enough graded questions for your goal yet.')
    expect(deckWords({ status: 'insufficient_cards', reason: 'goal_has_no_graded_topics' })).toMatch(/no graded questions/)
    expect(deckWords({ status: 'goal_changed' })).toMatch(/goal changed/)
    expect(deckWords({ status: 'stopped' })).toMatch(/stopped/)
    expect(deckWords({ status: 'disabled' })).toMatch(/switched off/)
    expect(deckWords({ status: 'ready' })).toBeNull()
    expect(adaptDeck({ status: 'stopped', cards: [] }).note).toMatch(/stopped/)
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
    expect(t[0]).toMatchObject({ id: 'td-7', liveId: 7, liveStatus: 'accepted', t: 'Read chapter 6', when: 'By 2026-12-10' })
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
})
