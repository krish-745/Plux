import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { addBack, DEEP, evidencePoints, fitBand, GOALS, overrideLine, paperAsks, paperById, papersLine, PAPER_SETS, radarOf, runway, skipList, trailNotes } from './planRules'

afterEach(() => {
  trailNotes.added = []
  journey.personaId = 'sde'
})

describe('the honest radar (AIR-00)', () => {
  it('gives every card exactly one of three tags', () => {
    expect(radarOf({ id: 'sql' })).toBe('AI-amplified')
    expect(radarOf({ id: 'git' })).toBe('Human edge')
    expect(radarOf({ id: 'anything-else' })).toBe('Foundation')
  })
})

describe('the past-paper gate (EXM-01)', () => {
  it('needs 3 dated papers, 2 asks and a passed spot check', () => {
    expect(papersLine(3, PAPER_SETS.CS310)).toBe('In 3 of our 4 past papers')
    expect(papersLine(1, PAPER_SETS.CS310)).toBe(null)
    expect(papersLine(2, PAPER_SETS.CS301)).toBe(null)
    expect(papersLine(4, { course: 'x', dated: 5, spotCheck: false })).toBe(null)
  })
})

describe('what this paper asks (EXM-03)', () => {
  it('ranks topics by count with the student’s proof word, and hides the ones asked once', () => {
    const a = paperAsks(paperById('os-midsem')!)
    expect(a.rows[0]!.t).toBe('CPU scheduling')
    expect(a.rows[0]!.word).toBe('In progress')
    expect(a.rows.map((r) => r.n)).toEqual([4, 3, 3, 2])
    expect(a.once).toBe(1)
  })
  it('shows nothing for a course without enough dated papers', () => {
    expect(paperAsks(paperById('ds-midsem')!).gated).toBe(true)
  })
})

describe('the CPI runway (OUT-14, R-142)', () => {
  const terms = [{ n: 'A', credits: 20 }, { n: 'B', credits: 20 }]
  it('works out the SPI needed per term, rounded up', () => {
    expect(runway(8, 40, 8.5, terms).need).toBe(9)
    expect(runway(7, 60, 7.5, terms).need).toBe(8.25)
  })
  it('says not reachable when even 10s won’t do it, and still names the SPI that keeps a CPI already there', () => {
    expect(runway(6, 100, 9, terms).need).toBe(null)
    expect(runway(9, 40, 8, terms).already).toBe(true)
    expect(runway(9, 40, 8, terms).need).toBe(7)
  })
})

describe('interest and evidence (R-022, R-340, R-343)', () => {
  it('bands by course coverage and outside hours, with no single score', () => {
    expect(fitBand(0.72, 2)).toBe('Aligned')
    expect(fitBand(0.4, 5)).toBe('Bridgeable')
    expect(fitBand(0.4, 9)).toBe('Stretch')
    expect(fitBand(null, 0)).toBe('Off-catalogue')
    for (const g of GOALS) expect(Object.keys(g)).not.toContain('score')
  })
  it('the override keeps the goal and states hours and what is pushed out', () => {
    expect(overrideLine(GOALS[0]!)).toBe(null)
    expect(overrideLine(GOALS[3]!)).toMatch(/about 8 more hours a week, and it pushes out/)
  })
  it('asks which to test first only when the evidence points elsewhere', () => {
    expect(evidencePoints()).toBe(null)
    expect(evidencePoints([GOALS[1]!, GOALS[0]!])?.id).toBe('sde')
  })
})

describe('the trail’s ending (TRL-08) and the deep goals (03g §4)', () => {
  it('lists only goal-only topics, and one tap adds a topic back', () => {
    expect(skipList().map((x) => x.id)).toEqual(['rbt', 'fft'])
    addBack('rbt')
    expect(skipList().map((x) => x.id)).toEqual(['fft'])
  })
  it('draws all five deep goals with a goal mock', () => {
    expect(DEEP.map((g) => g.id)).toEqual(['quant', 'designer', 'founder', 'upsc', 'higher'])
    for (const g of DEEP) expect(g.mock.length).toBeGreaterThan(0)
  })
})
