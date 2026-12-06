import { beforeEach, describe, expect, it } from 'vitest'
import { STAGE_W, arcPoint } from './Wheel'
import { spinEase, spring } from './stage'
import { DECK } from './data'
import { act, boardHref, dayDone, dealt, ics, left, nextOpen, packSkill, proofDays, stepOf, today } from './state'

describe('Today riff v2 rules', () => {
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

  it('tops the wheel at its centre and keeps it symmetric', () => {
    const top = arcPoint(0)
    expect(top.x).toBe(STAGE_W / 2); expect(top.rot).toBe(0)
    const l = arcPoint(-144), r = arcPoint(144)
    expect(l.x + r.x).toBeCloseTo(STAGE_W); expect(l.y).toBeCloseTo(r.y); expect(l.y).toBeGreaterThan(top.y)
  })

  it('runs the stage easings from 0 to 1', () => {
    expect(spinEase(0)).toBeCloseTo(0); expect(spinEase(1)).toBeCloseTo(1)
    expect(spring(0)).toBe(0); expect(spring(1)).toBe(1)
  })

  it('builds a calendar file locally', () => {
    expect(ics('x', '20261207T103000Z', '20261207T110000Z', 'room')).toContain('BEGIN:VEVENT')
  })
})

describe('Today riff v2 live pack and board', () => {
  it('reveals the live step’s topic in a pack, never the sample’s first card', () => {
    const live = { reached: true, today: { step: { topic: 'graphs', topic_name: 'Graphs', minutes: 10 } }, deck: { cards: [] } } as never
    const sk = packSkill({ ...today, live, scenario: 'normal' })
    expect(sk?.id).toBe('graphs')
    // 6 Dec: only a topic the Board draws a lesson for opens it; any other practises in the Arena
    expect(boardHref('graphs')).toBe('/mvp#arena')
    expect(boardHref('bst')).toBe('/mvp#board/bst')
    expect(boardHref('recursion_call_stack')).toBe('/mvp#board/recursion')
    expect(boardHref()).toBe('/mvp#board')
  })
})
