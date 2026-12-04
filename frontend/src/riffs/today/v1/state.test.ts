import { beforeEach, describe, expect, it } from 'vitest'
import { arcAt, apexOrder } from './Arc'
import { DECK } from './data'
import { act, dayDone, dealt, ics, left, nextOpen, proofDays, stepOf, today } from './state'

describe('Today riff v1 rules', () => {
  beforeEach(() => act.scenario('normal'))

  it('caps the step at 5 minutes in a slammed week', () => {
    act.scenario('slammed')
    act.time(30)
    expect(stepOf(today).min).toBe(5)
  })

  it('opens a comeback on the warm-up, not the step', () => {
    act.scenario('comeback')
    expect(today.sel).toBe('w-arr')
    expect(dealt(today)[0]!.kind).toBe('warm')
  })

  it('reaches the stop line only when the step and every core card are done', () => {
    expect(dayDone(today)).toBe(false)
    act.start(); act.finish()
    expect(proofDays(today)).toBe(4)
    for (const c of DECK.filter((c) => !c.optional)) act.mark(c.id, 'done')
    expect(left(today)).toBe(0)
    expect(dayDone(today)).toBe(true)
    expect(nextOpen(today)).toBeNull()
  })

  it('marks a wrong pick and a "don’t know" differently', () => {
    const c = DECK[0]!
    act.answer(c, '5'); expect(today.deck[c.id]).toBe('wrong')
    act.answer(c, 'Don’t know'); expect(today.deck[c.id]).toBe('unsure')
    act.answer(c, '6'); expect(today.deck[c.id]).toBe('right')
  })

  it('puts the step at the apex and keeps the arc symmetric', () => {
    const o = apexOrder('S', ['a', 'b', 'c', 'd'])
    expect(o[2]).toBe('S')
    const l = arcAt(0, 5), r = arcAt(4, 5)
    expect(l.x).toBeCloseTo(-r.x); expect(l.y).toBeCloseTo(r.y); expect(arcAt(2, 5).y).toBe(0)
  })

  it('builds a calendar file locally', () => {
    expect(ics('x', '20261207T103000Z', '20261207T110000Z', 'room')).toContain('BEGIN:VEVENT')
  })
})
