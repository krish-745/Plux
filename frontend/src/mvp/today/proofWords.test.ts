import { afterEach, describe, expect, it } from 'vitest'
import { PROOF_WORD, edition } from '@/base/journey'

describe('proof words (G3, MOD-08, R-190)', () => {
  afterEach(() => {
    edition.mvp = false
  })
  it('/mvp shows only the four words', () => {
    edition.mvp = true
    expect(new Set(Object.values(PROOF_WORD))).toEqual(new Set(['Not started', 'In progress', 'Shaky', 'Proven']))
    expect(PROOF_WORD.claimed).toBe('Not started')
    expect(PROOF_WORD.fading).toBe('Shaky')
  })
  it('/ keeps the prototype words', () => {
    expect(PROOF_WORD.claimed).toBe('You said so')
    expect(PROOF_WORD.practising).toBe('Practising')
  })
})
