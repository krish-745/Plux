import { describe, expect, it } from 'vitest'
import { DONT, FEAR_LINE, UNSURE, trialWhy, trialsFrom, RAPID_MAX, RAPID_MIN, TEACH, TESTOUT, clock, gapOf, rapidDone, rapidFor, testoutLine, testoutProof, type Answer, type Q } from './onboard'

const ans = (q: Q, right: boolean, sure = true): Answer => ({ q, pick: right ? q.right : DONT, sure })

describe('teach-a-junior and the test-out (LOOP-23)', () => {
  it('every topic has three questions with its right answer among the options', () => {
    for (const t of TEACH) {
      const qs = TESTOUT[t.id]!
      expect(qs).toHaveLength(3)
      for (const q of qs) expect(q.options).toContain(q.right)
    }
  })
  it('three right and sure proves the card; a guess or a miss does not', () => {
    const qs = TESTOUT.recursion!
    expect(testoutProof(qs.map((q) => ans(q, true)))).toBe('proven')
    expect(testoutProof(qs.map((q, i) => ans(q, true, i !== 2)))).toBe('practising')
    expect(testoutProof([ans(qs[0], true), ans(qs[1], false), ans(qs[2], false)])).toBe('new')
  })
  it('writes the evidence in plain counts', () => {
    const qs = TESTOUT.bst!
    expect(testoutLine([ans(qs[0], true), ans(qs[1], true, false), ans(qs[2], false)])).toBe('2 of 3 on the test-out, 1 a guess')
  })
  it('times the first clock in minutes and seconds', () => {
    expect(clock(100_000)).toBe('1 min 40 s')
    expect(clock(42_000)).toBe('42 s')
  })
})

describe('rapid fire (LOOP-20)', () => {
  it('never asks fewer than 3 or more than 8', () => {
    const queue = rapidFor('sde')
    expect(queue.length).toBeLessThanOrEqual(RAPID_MAX)
    const miss = queue.map((q) => ans(q, false))
    expect(rapidDone(miss.slice(0, 2), queue)).toBe(false)
    expect(rapidDone(miss.slice(0, RAPID_MIN), queue)).toBe(true)
    const right = queue.map((q) => ans(q, true))
    expect(rapidDone(right.slice(0, RAPID_MAX - 1), queue)).toBe(false)
    expect(rapidDone(right, queue)).toBe(true)
  })
  it('skips the topic already tested out', () => {
    expect(rapidFor('sde', 'graphs').some((q) => q.skill === 'graphs')).toBe(false)
  })
  it('names the first gap, or none', () => {
    const queue = rapidFor('pm')
    expect(gapOf([ans(queue[0]!, true), ans(queue[1]!, false), ans(queue[2]!, false)])).toBe(queue[1]!.skill)
    expect(gapOf(queue.map((q) => ans(q, true)))).toBeNull()
  })
})

describe('YAP-01: the undecided get two or three trials', () => {
  it('ranks the journeys the answers lean to', () => {
    expect(trialsFrom(['Building something that works', 'An ML course', 'Wasting a year on the wrong thing'])).toEqual(['ai', 'sde'])
    expect(trialsFrom(['Working out what people need', 'A poster or a fest design'])).toEqual(['design', 'pm'])
  })
  it('always offers at least two, topped up from the planned journeys', () => {
    expect(trialsFrom(['Poking at data', 'Nothing yet'])).toEqual(['ai', 'sde'])
    expect(trialsFrom([])).toEqual(['sde', 'pm'])
  })
  it('never more than three', () => {
    expect(trialsFrom(['Building something that works', 'Running a club event', 'A poster or a fest design']).length).toBe(3)
  })
  it('says why each trial is there', () => {
    expect(trialWhy('ai', ['Poking at data'])).toBe('You said: poking at data.')
    expect(Object.keys(FEAR_LINE)).toEqual(UNSURE[2]!.options.map((o) => o.t))
  })
})
