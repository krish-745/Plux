import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { resetToday, week } from './deck'
import { resetAll } from './log'
import {
  answerLine,
  chargeOf,
  chargePacks,
  continuityLine,
  contentsOf,
  countdown,
  dayDone,
  dayFromDate,
  dow,
  exams,
  gapNow,
  icsFor,
  isComeback,
  lapseLine,
  nextExam,
  packs,
  resetRhythm,
  rhythm,
  setExamDay,
  slammed,
  slips,
  spend,
  stopLine,
  undated,
  weather,
  weekPattern,
  weekStart
} from './rhythm'

afterEach(() => {
  resetAll()
  resetToday()
  resetRhythm()
  journey.personaId = 'sde'
})

describe('the lapse line (CMB-01)', () => {
  it('matches the PRD table', () => {
    const every = (step: number) => Array.from({ length: 11 }, (_, i) => i * step)
    expect(lapseLine(every(1))).toBe(3)
    expect(lapseLine(every(2))).toBe(4)
    expect(lapseLine([0, 3, 7, 10, 14, 17, 21, 24, 28, 31])).toBe(6)
    expect(lapseLine([0, 1, 7, 8, 14, 15, 21, 22, 28, 29])).toBe(8)
    expect(lapseLine(every(7))).toBe(9)
  })
  it('falls back to the week target with fewer than 5 gaps, held between 3 and 10', () => {
    expect(lapseLine([0, 2], 4)).toBe(4)
    expect(lapseLine([0], 2)).toBe(6)
    expect(lapseLine([0, 30, 60, 90, 120, 150])).toBe(10)
  })
  it('does not count exam or campus-weather days in the gap', () => {
    expect(gapNow([0], 5, () => false)).toBe(5)
    expect(gapNow([0], 5, (d) => d === 2 || d === 3)).toBe(3)
  })
  it('a comeback needs the gap to reach the line, and comes at most once a week', () => {
    expect(isComeback(0)).toBe(false)
    week.days = []
    expect(isComeback(1)).toBe(true)
    rhythm.lastComeback = -2
    expect(isComeback(1)).toBe(false)
  })
})

describe('the stop rule (ECO-06, ECO-10)', () => {
  it('says the day is done when the minutes are spent, and Keep going halves points', () => {
    spend(6, true, 10)
    expect(dayDone(10)).toBe(false)
    spend(6, true, 10)
    expect(dayDone(10)).toBe(true)
    expect(stopLine()).toBe('2 proofs, +20. That’s the day.')
    rhythm.keepGoing = true
    expect(dayDone(10)).toBe(false)
    spend(2, true, 10)
    expect(rhythm.points).toBe(25)
  })
})

describe('packs (PACK-01 to PACK-07)', () => {
  it('charges on proof-days, not on time', () => {
    const silver = chargeOf('silver', 0)
    expect(silver.need).toBe(4)
    expect(silver.fill).toBeLessThan(1)
    packs.since.silver = -7
    week.days = []
    expect(chargePacks(0, [-6, -5, -3]).some((p) => p.tier === 'silver')).toBe(false)
    expect(chargePacks(0, [-6, -5, -3, -1]).some((p) => p.tier === 'silver')).toBe(true)
  })
  it('draws the same contents for the same student and pack, all listed', () => {
    const a = contentsOf('gold', 'gold-30')
    expect(contentsOf('gold', 'gold-30')).toEqual(a)
    expect(a.contents).toContain('A boss challenge, mock-round sized')
  })
  it('keeps unopened packs: no shelf cap, nothing expires', () => {
    chargePacks(0)
    packs.since.bronze = -3
    const n = chargePacks(0, [-3, -2, -1]).length
    expect(n).toBeGreaterThanOrEqual(2)
  })
})

describe('exam dates (EXM-02, KNW-20)', () => {
  it('counts down only to a real date and asks for the missing one', () => {
    expect(countdown(nextExam(0)!, 0)).toBe('OS mid-sem in 19 days')
    expect(undated()!.short).toBe('DS')
    setExamDay('CS301', dayFromDate('2026-11-20')!)
    expect(exams.list.find((e) => e.short === 'DS')!.day).toBe(8)
    expect(countdown(nextExam(0)!, 0)).toBe('DS mid-sem in 8 days')
    expect(undated()).toBe(null)
  })
  it('asks how an exam went 1 to 7 days after, never a mark', () => {
    const l = continuityLine(21)
    expect(l?.kind).toBe('exam')
    expect(l!.chips).toEqual(['Fine', 'Shaky', 'Skip'])
    expect(answerLine(l!, 'Shaky', 21)).toMatch(/won’t keep the marks/)
    expect(continuityLine(21)).toBe(null)
  })
})

describe('the continuity line (KNW-21, KNW-28)', () => {
  it('follows up a promise with 0 first, once', () => {
    const l = continuityLine(0)!
    expect(l.kind).toBe('promise')
    expect(l.chips[0]).toBe('0')
    expect(answerLine(l, '1', 0)).toBe('1 of 3 this week. Keep 3, or try 2?')
    expect(continuityLine(0)).toBe(null)
  })
  it('never shows on a comeback', () => {
    expect(continuityLine(0, true)).toBe(null)
  })
  it('names a life event in the student’s words, and a sensitive one only by its date word', () => {
    const l = continuityLine(4)
    expect(l?.kind === 'promise').toBe(true)
    answerLine(l!, '3', 4)
    rhythm.lineShownOn = null
    const life = continuityLine(4)!
    expect(life.text).toBe('After the hostel move, an easy start. One review?')
  })
})

describe('the weekly reckoning (KNW-25) and campus weather (OUT-12)', () => {
  it('offers a pattern only with 3 or more instances, about days', () => {
    expect(weekPattern(0, [])?.missed).toBeGreaterThanOrEqual(3)
    const daily = Array.from({ length: 40 }, (_, i) => -35 + i)
    expect(weekPattern(0, daily)).toBe(null)
  })
  it('a slammed week names what slips and counts as kept', () => {
    slammed(0)
    expect(weather.on).toBe(true)
    expect(weather.days).toContain(3)
    expect(weather.days).not.toContain(4)
    expect(slips().length).toBeGreaterThan(0)
  })
  it('weeks start on Monday; day 0 is a Thursday', () => {
    expect(dow(0)).toBe(4)
    expect(weekStart(0)).toBe(-3)
  })
})

describe('the calendar file (REM-02)', () => {
  it('books the moment with a fixed id, so a new booking replaces the old', () => {
    const ics = icsFor(1, 'after dinner', 20, 'http://localhost/mvp#today')
    expect(ics).toContain('DTSTART:20261113T213000')
    expect(ics).toContain('DTEND:20261113T215000')
    expect(ics).toContain('UID:plux-next-session')
    expect(icsFor(1, 'before bed', 45, '')).toContain('DTEND:20261113T231500')
  })
})

describe('the class recap (CLS-01)', async () => {
  const { buildDeck } = await import('./deck')
  it('deals two questions on the lecture after a timetabled class, and none on a day without one', () => {
    expect(buildDeck(0).filter((c) => c.kind === 'recap').length).toBe(2)
    expect(buildDeck(1).some((c) => c.kind === 'recap')).toBe(false)
  })
})
