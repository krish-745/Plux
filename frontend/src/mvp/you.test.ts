import { beforeEach, describe, expect, it } from 'vitest'
import { activeSkills } from '@/base/journey'
import { arena, solo } from './arena'
import { SURE_MIN, beliefOf, forgetEverything, listedModels, memory, resetMemory, soloReady, sureReady } from './you'

beforeEach(() => resetMemory())

describe('the reads show only after enough data (R-033, R-127)', () => {
  it('Sure and right waits for 20 judgments', () => {
    const r = (total: number) => ({ sure: { right: 1, total }, solo: { alone: 0, tried: 0 } })
    expect(sureReady(r(SURE_MIN - 1))).toBe(false)
    expect(sureReady(r(SURE_MIN))).toBe(true)
  })
  it('the solo rate matches the practice log', () => {
    const before = solo()
    arena.tries.push({ ok: true, hints: 0 }, { ok: true, hints: 1 }, { ok: false, hints: 0 })
    expect(solo()).toEqual({ alone: before.alone + 1, tried: before.tried + 3 })
    expect(soloReady({ sure: { right: 0, total: 0 }, solo: solo() })).toBe(true)
    arena.tries.splice(-3)
  })
})

describe('what Plux thinks you know (YOU-10, MOD-08)', () => {
  it('uses the card’s own evidence line, so every place says the same numbers', () => {
    for (const s of activeSkills().filter((x) => x.proof === 'proven' || x.proof === 'fading' || x.proof === 'practising')) expect(beliefOf(s).line.startsWith(s.ev.replace(/\.$/, ''))).toBe(true)
  })
  it('a claim reads Not started, with the claim in the line', () => {
    const s = { ...activeSkills()[0]!, proof: 'claimed' as const }
    const b = beliefOf(s)
    expect(b.word).toBe('Not started')
    expect(b.line).toBe('You said you know it. Not tested yet.')
    expect(b.claim).toBe(true)
  })
  it('invents no counts when nothing was recorded', () => {
    const s = activeSkills().find((x) => x.proof === 'proven')!
    expect(beliefOf(s).why).toBe('')
  })
})

describe('settings (R-046)', () => {
  it('shows a model menu only with more than one model', () => {
    expect(listedModels('?dev')).toHaveLength(1)
    expect(listedModels('?models=3')).toHaveLength(1)
    expect(listedModels('?dev&models=3')).toHaveLength(3)
  })
})

describe('what Plux keeps (KNW-33, R-305)', () => {
  it('Forget everything leaves 0 rows', () => {
    expect(memory.rows.length).toBeGreaterThan(0)
    forgetEverything()
    expect(memory.rows).toHaveLength(0)
  })
})
