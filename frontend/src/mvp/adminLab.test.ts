import { describe, expect, it } from 'vitest'
import { PERSONAS, type Persona, type PersonaId } from '@/base/journey'
import { WEEKS_LEFT, coverage, dropCourse, fastK, cautious, filterBank, halveHours, leverSuite, runPreset, servable, simulate, snapOf, wilsonLow } from './adminLab'
import { BANK, SUITES, decide, lab, ratchet, resetLab, sampleGrid, winner } from './evalLab'

const P: Record<PersonaId, Persona> = JSON.parse(JSON.stringify(PERSONAS))

describe('judge presets (R-053)', () => {
  it('score up proves a card, takes its hours out and names the edit', () => {
    const r = runPreset('up', P.sde, P.pm)
    expect(r.after.readiness).toBeGreaterThan(r.before!.readiness)
    expect(r.rows.some((x) => x.kind === 'proven')).toBe(true)
    expect(r.card.why).toContain('You edited')
    expect(r.after.version).toBe(r.before!.version + 1)
  })
  it('score down inserts a guided refresher before the card', () => {
    const r = runPreset('down', P.sde, P.pm)
    const i = r.after.cards.findIndex((c) => c.id.endsWith('-refresh'))
    expect(i).toBeGreaterThanOrEqual(0)
    expect(r.after.cards[i + 1]!.support).toBe('guided')
    expect(r.after.readiness).toBeLessThan(r.before!.readiness)
  })
  it('halved hours keep every core card and stash the rest with its cost, or say it can’t fit', () => {
    const before = { ...snapOf(P.sde), hours: 2 }
    const r = halveHours(before)
    for (const c of before.cards.filter((c) => c.weight === 'core')) expect(r.after.cards.some((d) => d.id === c.id)).toBe(true)
    expect(r.after.weeks <= WEEKS_LEFT || !!r.after.infeasible).toBe(true)
    expect(r.after.infeasible).toMatch(/hours a week/)
    expect(r.after.options).toHaveLength(3)
  })
  it('a dropped course never leaves a card without a course or an outside step', () => {
    const r = dropCourse(P.sde, snapOf(P.sde), 'CS201')
    expect(r.after.cards.some((c) => c.course === 'CS201')).toBe(false)
    expect(r.after.cards.every((c) => c.course || c.note)).toBe(true)
    expect(r.rows.some((x) => x.kind === 'course')).toBe(true)
  })
  it('the lever suite passes on every sample student', () => {
    const rows = leverSuite(P)
    expect(rows).toHaveLength(6)
    for (const r of rows) for (const x of r.results) expect(x.pass, `${r.id} on ${x.persona}`).toBe(true)
  })
})

describe('admin clock (R-036)', () => {
  it('a week has five proof-days, a pack, and the streak resets on a missed day', () => {
    const s = simulate(0, 7, 6, [])
    expect(s.proofDays).toBe(5)
    expect(s.packs).toBe(1)
    expect(s.reviews).toBe(20)
    expect(s.streak).toBe(1)
  })
  it('30 days fades proven cards with thin evidence only', () => {
    const s = simulate(0, 30, 6, [{ id: 'a', t: 'A', tally: { right: 2, total: 2 } }, { id: 'b', t: 'B', tally: { right: 5, total: 5 } }])
    expect(s.fading).toEqual(['a'])
    expect(s.lines.some((l) => l.includes('A started fading'))).toBe(true)
  })
})

describe('question bank and proof rule (R-026, R-039, R-025, R-246)', () => {
  it('proposed items never prove and figure items are never served without the figure', () => {
    for (const i of BANK) {
      if (i.trust === 'proposed') expect(servable(i)).toBe(false)
      if (i.needsFigure && !i.figure) expect(servable(i)).toBe(false)
    }
    expect(filterBank(BANK, 'all', true).every((i) => i.needsFigure)).toBe(true)
    const cov = coverage(BANK, [{ id: 'arrays', t: 'Arrays', weight: 'core' }])
    expect(cov[0]!.n).toBe(BANK.filter((i) => i.unit === 'arrays' && servable(i)).length)
  })
  it('fast-K needs three right at 75% with no hint; the cautious bound is stricter on small samples', () => {
    expect(fastK({ right: 3, total: 4 })).toBe(true)
    expect(fastK({ right: 3, total: 4, hinted: 1 })).toBe(false)
    expect(cautious({ right: 3, total: 4 })).toBe(false)
    expect(cautious({ right: 12, total: 13 })).toBe(true)
    expect(wilsonLow(0, 0)).toBe(0)
  })
})

describe('eval lab (EVL-01, 04, 06)', () => {
  it('the winner is in budget and cheapest near the best', () => {
    const g = sampleGrid()
    expect(g).toHaveLength(48)
    const w = winner(g, 'narration', 2500)!
    expect(w.ms).toBeLessThanOrEqual(2500)
    expect(winner(g, 'narration', 1)).toBeNull()
  })
  it('the bar rises only after two passing runs, and never moves back', () => {
    const fp = SUITES.find((s) => s.id === 'false-proven')!
    expect(ratchet(fp)).toBe(4.5)
    expect(ratchet({ ...fp, runs: [4, 6] })).toBe(5)
    expect(ratchet({ ...fp, runs: [4] })).toBe(5)
  })
  it('adding a generated failure grows the cases once', () => {
    resetLab()
    decide('g-41', 'added')
    decide('g-41', 'added')
    expect(lab.cases).toBe(215)
    decide('g-42', 'dismissed')
    expect(lab.queue.find((c) => c.id === 'g-42')!.state).toBe('dismissed')
    resetLab()
  })
})
