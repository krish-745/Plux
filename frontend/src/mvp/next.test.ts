import { describe, expect, it } from 'vitest'
import { daysToExam, phaseOn } from './calendar'
import { fits, rank, wordsFor, type Candidate } from './next'

const c = (id: string, proof: Candidate['proof'], more: Partial<Candidate> = {}): Candidate => ({ id, t: id, proof, ev: 'ev', unblocks: 0, shared: false, ...more })

describe('the next-step rule (HOME-09)', () => {
  const cards = [c('graphs', 'new', { shared: true }), c('bst', 'practising'), c('recursion', 'fading'), c('sql', 'new', { unblocks: 4 }), c('sched', 'practising', { sprintIn: 8 })]
  it('puts a sprint first, then a lapsing review, then what unblocks most, then shared, then the next card', () => {
    expect(rank(cards, 30, true).map((p) => [p.id, p.why])).toEqual([
      ['sched', 'sprint'], ['recursion', 'review'], ['sql', 'unblocks'], ['graphs', 'shared'], ['bst', 'next']
    ])
  })
  it('ignores sharing once the student has converged', () => {
    expect(rank(cards, 30, false).find((p) => p.id === 'graphs')!.why).toBe('next')
  })
  it('a sprint only counts within ten days of the exam', () => {
    expect(rank([c('sched', 'practising', { sprintIn: 15 })], 30, true)[0]!.why).toBe('next')
  })
  it('five minutes only fits a card already started', () => {
    expect(rank(cards, 5, true).map((p) => p.id)).toEqual(['sched', 'recursion', 'bst'])
    expect(fits(c('x', 'new'), 10)).toBe(true)
  })
  it('never offers a proven card', () => {
    expect(rank([c('arrays', 'proven')], 30, true)).toEqual([])
  })
  it('words the step for the time there is', () => {
    expect(wordsFor(rank(cards, 5, true)[1]!).title).toBe('One question on recursion')
    expect(wordsFor(rank(cards, 10, true)[1]!).title).toBe('Keep your recursion card')
  })
})

describe('the calendar (CAL)', () => {
  it('runs teaching, sprint, exam, marks', () => {
    expect(phaseOn(0)).toBe('teaching')
    expect(phaseOn(9)).toBe('sprint')
    expect(phaseOn(19)).toBe('exam')
    expect(phaseOn(22)).toBe('marks')
    expect(phaseOn(44)).toBe('registration')
    expect(phaseOn(58)).toBe('results')
    expect(daysToExam(9)).toBe(10)
  })
})

import { weekPlan } from './next'
describe('the week (PLAN-04)', () => {
  const ranked = rank([c('sched', 'practising', { sprintIn: 8 }), c('recursion', 'fading'), c('bst', 'practising'), c('graphs', 'new')], 30, true)
  it('puts a sprint card on every day and stays inside the hours given', () => {
    const w = weekPlan(ranked, 0, 4)
    expect(w).toHaveLength(7)
    expect(w.every((d) => d.picks.some((p) => p.id === 'sched'))).toBe(true)
    expect(w.reduce((s, d) => s + d.minutes, 0)).toBeLessThanOrEqual(240)
  })
  it('spreads the rest in rank order, never more than an hour a day', () => {
    const w = weekPlan(ranked, 0, 6)
    expect(w.every((d) => d.minutes <= 60)).toBe(true)
    expect(w.flatMap((d) => d.picks.map((p) => p.id)).filter((id) => id !== 'sched')).toEqual(['recursion', 'bst', 'graphs'])
  })
})
