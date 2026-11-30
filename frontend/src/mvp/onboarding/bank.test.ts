import { describe, expect, it } from 'vitest'
import { DONT, MICRO, RAPID_MAX, TOPICS, gapOf, outcomeOf, rapidDone, rapidFor, took, type Answer, type Q } from './bank'

const ans = (q: Q, right: boolean): Answer => ({ q, pick: right ? q.right : DONT })

describe('teach a junior (LOOP-23, R-021)', () => {
  it('every topic has three questions with the right answer among the options, and a way to say I don’t know', () => {
    for (const t of TOPICS) {
      expect(t.qs).toHaveLength(3)
      for (const q of t.qs) {
        expect(q.options).toContain(q.right)
        expect(q.options).toContain(DONT)
      }
    }
    expect(MICRO.q.options).toContain(MICRO.q.right)
  })
  it('a profile naming linear algebra gets three questions on it and can prove it', () => {
    const la = TOPICS.find((t) => t.t === 'Linear algebra')!
    const o = outcomeOf(la.qs.map((q) => ans(q, true)))
    expect(o).toMatchObject({ word: 'Proven', level: 'Intermediate', right: 3, total: 3 })
  })
  it('two of three is Beginner evidence, In progress, never Proven', () => {
    const [a, b, c] = TOPICS[0]!.qs
    expect(outcomeOf([ans(a, true), ans(b, false), ans(c, true)])).toMatchObject({ word: 'In progress', level: 'Beginner' })
  })
  it('none right leaves it Not started with no level', () => {
    expect(outcomeOf(TOPICS[0]!.qs.map((q) => ans(q, false)))).toMatchObject({ word: 'Not started', level: null })
  })
  it('the claim-nothing lesson tops out at Beginner, since one item never proves a card', () => {
    expect(outcomeOf([ans(MICRO.q, true)])).toMatchObject({ word: 'In progress', level: 'Beginner' })
  })
  it('says the time code measured', () => {
    expect(took(48_400)).toBe('48 s')
    expect(took(72_000)).toBe('1 min 12 s')
  })
})

describe('rapid fire (LOOP-20, R-020)', () => {
  const qs = rapidFor('sde')
  it('asks 3 to 8 questions, and skips the topic the opener already tested', () => {
    expect(qs.length).toBeGreaterThanOrEqual(3)
    expect(qs.length).toBeLessThanOrEqual(RAPID_MAX)
    expect(rapidFor('pm').length).toBeLessThanOrEqual(RAPID_MAX)
    expect(rapidFor('sde', 'recursion').some((q) => q.skill === 'recursion')).toBe(false)
  })
  it('never stops before three answers, even after a gap', () => {
    expect(rapidDone([ans(qs[0]!, false)], qs.length)).toBe(false)
    expect(rapidDone([ans(qs[0]!, false), ans(qs[1]!, true)], qs.length)).toBe(false)
  })
  it('stops at the first gap once three are answered, and that gap is where week one starts', () => {
    const a = [ans(qs[0]!, true), ans(qs[1]!, true), ans(qs[2]!, false)]
    expect(rapidDone(a, qs.length)).toBe(true)
    expect(gapOf(a)).toBe(qs[2]!.skill)
  })
  it('keeps going while every answer is right, and stops at the end of the list', () => {
    const right = qs.map((q) => ans(q, true))
    expect(rapidDone(right.slice(0, 4), qs.length)).toBe(false)
    expect(rapidDone(right, qs.length)).toBe(true)
    expect(gapOf(right)).toBeNull()
  })
})
