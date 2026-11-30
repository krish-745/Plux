import { describe, expect, it } from 'vitest'
import { afterAnswer, askWhy, dayDone, deckFor, firstQuestion, isComeback, lapseLine, MAX_TODOS, needsRapidFire, RHYTHM_GAP, stopLine, todosFor, week } from './rules'

describe('Daily Deck (DLY, R-032)', () => {
  it('is 3 to 5 cards, and the same student on the same day gets the same deck', () => {
    for (const persona of ['sde', 'pm'] as const)
      for (let day = -10; day < 30; day++) {
        const d = deckFor({ persona, day })
        expect(d.length).toBeGreaterThanOrEqual(3)
        expect(d.length).toBeLessThanOrEqual(5)
        expect(deckFor({ persona, day })).toEqual(d)
        expect(d[0]!.kind === 'recall' || d[0]!.kind === 'teach').toBe(true)
      }
  })
  it('a card with no question becomes a two-line teach-back (DLY-07)', () => {
    const decks = Array.from({ length: 40 }, (_, day) => deckFor({ persona: 'sde', day }))
    const teach = decks.flat().find((c) => c.kind === 'teach')
    expect(teach?.title).toBe('No test for this yet. Teach it back in two lines?')
    expect(teach?.q).toBeUndefined()
  })
  it('insider cards always cite the knowledge base; quests carry a real date', () => {
    const all = Array.from({ length: 40 }, (_, day) => deckFor({ persona: 'sde', day })).flat()
    for (const c of all.filter((c) => c.kind === 'insider')) expect(c.source).toMatch(/knowledge base/)
    for (const c of all.filter((c) => c.kind === 'quest')) expect(c.due).toBeTruthy()
  })
  it('exam week is quiet: recall only', () => {
    for (let day = 0; day < 14; day++) for (const c of deckFor({ persona: 'sde', day, examWeek: true })) expect(['recall', 'teach']).toContain(c.kind)
  })
  it('the first screen’s question is the deck’s first recall card', () => {
    const d = deckFor({ persona: 'sde', day: 0 })
    expect(firstQuestion(d)?.kind).toBe('recall')
  })
  it('swipe right then a wrong answer leaves the proof unchanged (R-032)', () => {
    expect(afterAnswer('fading', false)).toEqual({ proof: 'fading', counts: false })
    expect(afterAnswer('fading', true)).toEqual({ proof: 'proven', counts: true })
    expect(afterAnswer('practising', true).proof).toBe('practising')
  })
})

describe('the week and the stop line (ECO-04, ECO-06, R-196, R-156)', () => {
  it('a new student sees 4 as the target, and the student can set 2 to 7', () => {
    expect(week([false, false, false, false, false, false, false])).toMatchObject({ kept: 0, target: 4, left: 4, done: false })
    expect(week([true, true, false, true, true, false, false])).toMatchObject({ done: true, left: 0 })
    expect(week([], 1).target).toBe(2)
    expect(week([], 9).target).toBe(7)
  })
  it('the day is done when the deck is empty and the step is done', () => {
    expect(dayDone(0, true)).toBe(true)
    expect(dayDone(1, true)).toBe(false)
    expect(stopLine(3, 40)).toBe('3 proofs, +40. That’s the day.')
    expect(stopLine(1, 10)).toBe('1 proof, +10. That’s the day.')
  })
})

describe('comebacks (CMB, R-195)', () => {
  it('lines of 3, 4, 6 and 8 days for the four rhythms', () => {
    expect([RHYTHM_GAP.daily, RHYTHM_GAP.alternate, RHYTHM_GAP.twice, RHYTHM_GAP.weekends].map(lapseLine)).toEqual([3, 4, 6, 8])
    expect(lapseLine(RHYTHM_GAP.weekly)).toBe(9)
    expect(lapseLine(30)).toBe(10)
  })
  it('a comeback starts at the line, and rapid fire only past twice the line', () => {
    expect(isComeback(2, 1)).toBe(false)
    expect(isComeback(3, 1)).toBe(true)
    expect(needsRapidFire(5, 1)).toBe(false)
    expect(needsRapidFire(6, 1)).toBe(true)
  })
  it('asks what got in the way at most once a month', () => {
    expect(askWhy(null, 0)).toBe(true)
    expect(askWhy(-10, 0)).toBe(false)
    expect(askWhy(-30, 0)).toBe(true)
  })
})

describe('proactive to-dos (TODO-01, R-038)', () => {
  it('at most 3 open, each naming a plan card, a place, a time and how it’s checked', () => {
    for (const p of ['sde', 'pm'] as const) {
      const list = todosFor(p)
      expect(list.length).toBeGreaterThanOrEqual(1)
      expect(list.length).toBeLessThanOrEqual(MAX_TODOS)
      for (const t of list) {
        expect(t.card && t.place && t.check && t.mins).toBeTruthy()
        expect(t.path[1]).toBe(t.cardT)
      }
    }
  })
})
