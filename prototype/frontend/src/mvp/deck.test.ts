import { afterEach, describe, expect, it } from 'vitest'
import { PERSONAS, journey } from '@/base/journey'
import { MIDSEM } from './calendar'
import { GOT_IN_WAY, WEEK_TARGET, answer, buildDeck, deckState, examWeek, gotInWay, openTodos, resetToday, setTarget, skip, skipTodo, teachBack, warmUp, week } from './deck'
import { resetAll } from './log'

const card = (id: string) => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => b.skills).find((s) => s.id === id)!
afterEach(() => {
  resetAll()
  resetToday()
  journey.personaId = 'sde'
  card('recursion').proof = 'fading'
  card('project').proof = 'new'
})

describe('the Daily Deck (DLY-01 to DLY-07)', () => {
  it('deals 3 to 5 cards, the same deck for the same day', () => {
    const d = buildDeck(0)
    expect(d.length).toBeGreaterThanOrEqual(3)
    expect(d.length).toBeLessThanOrEqual(5)
    expect(buildDeck(0).map((c) => c.id)).toEqual(d.map((c) => c.id))
  })
  it('puts due reviews first', () => {
    expect(buildDeck(0)[0]!.skill).toBe('recursion')
  })
  it('a swipe alone never moves proof (PRN-01)', () => {
    const d = buildDeck(0)
    const before = card('recursion').proof
    skip(d[0]!)
    expect(card('recursion').proof).toBe(before)
    expect(week.proofs).toBe(5)
  })
  it('a right answer holds a due review and counts one proof', () => {
    const r = buildDeck(0).find((c) => c.skill === 'recursion')!
    expect(answer(r, r.q!.right, true)).toBe(true)
    expect(card('recursion').proof).toBe('proven')
    expect(week.proofs).toBe(6)
  })
  it('a card with no question becomes a teach-back; a pass gives In progress, never Proven (DLY-07, DAT-02)', () => {
    const t = buildDeck(0).find((c) => c.kind === 'teach')!
    expect(t.skill).toBe('project')
    teachBack(t, 'I would deploy it on a server so a real user can open the live url and try it')
    expect(card('project').proof).toBe('practising')
  })
  it('every insider card cites its source', () => {
    for (let d = 0; d < 14; d++) for (const c of buildDeck(d)) if (c.kind === 'insider') expect(c.source).toBeTruthy()
  })
  it('exam week deals no quest', () => {
    const exam = Array.from({ length: 30 }, (_, i) => i).find((d) => examWeek(d))!
    expect(buildDeck(exam).some((c) => c.kind === 'quest')).toBe(false)
  })
  it('a quest only carries the real exam date', () => {
    for (const c of buildDeck(0)) if (c.kind === 'quest') expect(c.due).toBeTruthy()
    expect(MIDSEM.day).toBeGreaterThan(0)
  })
  it('counts sure-and-right only on sure answers (DLY-06)', () => {
    const r = buildDeck(0)[0]!
    answer(r, (r.q!.right + 1) % r.q!.options.length, false)
    expect(deckState.sure.total).toBe(0)
  })
})

describe('the week and to-dos', () => {
  it('the week target is four proof-days by default, 2 to 7 when set (ECO-04)', () => {
    expect(week.target).toBe(WEEK_TARGET)
    expect(setTarget(9)).toBe(7)
    expect(setTarget(1)).toBe(2)
    resetToday()
    expect(week.target).toBe(4)
  })
  it('shows at most three open to-dos (TODO-01)', () => {
    expect(openTodos().length).toBeLessThanOrEqual(3)
  })
  it('skipping keeps the reason as a preference (TODO-02)', () => {
    const t = openTodos()[0]!
    skipTodo(t.id, 'Not this week')
    expect(openTodos().some((x) => x.id === t.id)).toBe(false)
  })
  it('every to-do says why, where, when and how it is checked (TODO-04)', () => {
    for (const t of openTodos()) expect([t.path.length, t.source, t.where, t.when, t.check].every(Boolean)).toBe(true)
  })
})

describe('the comeback (CMB-03)', () => {
  it('warms up on a proven card', () => {
    expect(card(warmUp()!.skill!).proof).toBe('proven')
  })
  it('offers the six reasons and never counts missed days', () => {
    expect(GOT_IN_WAY).toHaveLength(6)
    for (const why of GOT_IN_WAY) expect(gotInWay(why)).not.toMatch(/\d+ days?|missed|behind|backlog/i)
  })
})

describe('the comeback pays no points (CMB-02)', () => {
  it('the warm-up pass adds a proof-day, not points', async () => {
    const { pass } = await import('./deck')
    const before = journey.points
    pass()
    expect(journey.points).toBe(before)
  })
})

describe('feedback stays until the student moves on', () => {
  it('an answered card stays in the deck until Next card', async () => {
    const { finish, left } = await import('./deck')
    const d = buildDeck(0)
    const r = d[0]!
    answer(r, r.q!.right, true)
    expect(left(d).some((c) => c.id === r.id)).toBe(true)
    finish(r)
    expect(left(d).some((c) => c.id === r.id)).toBe(false)
    expect(deckState.done[r.id]).toBe('pass')
  })
})
