import { beforeEach, describe, expect, it } from 'vitest'
import { STAGE_W, arcPoint } from './Wheel'
import { spinEase, spring } from './stage'
import { DECK } from './data'
import { act, boardHref, dayDone, dealt, emptyDay, gated, ics, left, nextOpen, packSkill, packsOf, proofDays, stepOf, today } from './state'
import { PACKS } from './data'
import { setStrictLive } from '@/api/client'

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
    expect(boardHref('graphs')).toBe('/mvp#board/graphs')
  })
})

describe('Today v3 never shows a live student the sample', () => {
  it('a day with no step and no cards is empty, not done', () => {
    const live = { reached: true, today: { error: 'blocked' }, deck: { cards: [] }, packs: { list: [], on: true } } as never
    expect(emptyDay({ ...today, live, scenario: 'normal' })).toBe(true)
    expect(emptyDay({ ...today, live: null, scenario: 'normal' })).toBe(false)
  })
  it('a live day whose /packs failed has no packs, not the sample shelf', () => {
    const live = { reached: true, today: {}, packs: { list: [], on: false } } as never
    expect(packsOf({ live, scenario: 'normal' })).toEqual([])
    expect(packsOf({ live: null, scenario: 'normal' })).toBe(PACKS) // a demo with the backend away
  })
  it('gates a strict build until the day loads; the dev demo days stay open', () => {
    setStrictLive(true)
    try {
      expect(gated({ live: null, scenario: 'normal' })).toBe(true)
      expect(gated({ live: { reached: true } as never, scenario: 'normal' })).toBe(false)
      expect(gated({ live: null, scenario: 'exam' })).toBe(false)
    } finally { setStrictLive(false) }
    expect(gated({ live: null, scenario: 'normal' })).toBe(false) // a demo: no strict mode, nobody chosen
  })
})
