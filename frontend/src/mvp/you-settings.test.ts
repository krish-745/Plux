import { describe, expect, it } from 'vitest'
import { EFFORTS, effortFor, models } from './settings'
import { ENGINE_AFTER, SHOW_AFTER, sampleReads, soloRate, sureAndRight } from './reads'

describe('effort (R-046, MDL-04)', () => {
  it('offers Quick, Balanced and Deep, each with a speed hint', () => {
    expect(EFFORTS.map((e) => e.label)).toEqual(['Quick', 'Balanced', 'Deep'])
    for (const e of EFFORTS) expect(e.firstWords).toMatch(/\d s$/)
  })
  it('Quick applies to chat only; grading, plans and lessons keep their floor', () => {
    expect(effortFor('chat', 'quick')).toBe('quick')
    expect(effortFor('grading', 'quick')).toBe('balanced')
    expect(effortFor('plan', 'quick')).toBe('balanced')
    expect(effortFor('lesson', 'deep')).toBe('deep')
  })
  it('shows a model menu only when more than one model is up (MDL-01)', () => {
    expect(models('')).toHaveLength(1)
    expect(models('?models=2')).toHaveLength(2)
  })
})

describe('the reads (R-033, R-127)', () => {
  it('sure and right waits for 20 taps and feeds the engine only after 50', () => {
    const js = Array.from({ length: 19 }, () => ({ sure: true as const, right: true }))
    expect(sureAndRight(js)).toMatchObject({ shown: false, toGo: 1 })
    const more = [...js, { sure: true as const, right: false }]
    expect(sureAndRight(more)).toMatchObject({ shown: true, used: false, right: 19, of: 20 })
    expect(SHOW_AFTER).toBe(20)
    expect(ENGINE_AFTER).toBe(50)
  })
  it('solo rate counts only right answers with no hint, and shows after a session with hints', () => {
    expect(soloRate([{ hinted: false, right: true }])).toMatchObject({ shown: false })
    expect(soloRate([{ hinted: false, right: true }, { hinted: true, right: true }, { hinted: false, right: false }])).toMatchObject({ shown: true, alone: 1, of: 3 })
  })
  it('the sample reads the same every time, and has a not-enough-yet case', () => {
    expect(sampleReads('')).toEqual(sampleReads(''))
    expect(sureAndRight(sampleReads('').judgments).shown).toBe(true)
    expect(sureAndRight(sampleReads('?reads=few').judgments).shown).toBe(false)
    expect(soloRate(sampleReads('?reads=few').attempts).shown).toBe(false)
  })
})
