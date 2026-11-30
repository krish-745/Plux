import { afterEach, describe, expect, it } from 'vitest'
import { PERSONAS, PROOF_WORD, asksFor, evidenceLine, journey, levelOf, proofLabel, readiness, testable, type Skill } from '@/base/journey'
import { readinessOf } from './readiness'
import { tagsFor } from './tags'
import { actionLabel } from './cardAction'

const all = () => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => [...b.skills, b.more])
const card = (id: string) => all().find((s) => s.id === id)!
const base: Skill = { id: 'x', t: 'X', art: 'tree', weight: 'core', proof: 'new', ev: 'Not tested yet', courses: [] }

afterEach(() => {
  journey.personaId = 'sde'
})

describe('four proof words (MOD-08, R-190)', () => {
  it('uses only the four words', () => {
    expect(new Set(Object.values(PROOF_WORD))).toEqual(new Set(['Not started', 'In progress', 'Shaky', 'Proven']))
  })
  it('never shows the retired words on any card, label or evidence line', () => {
    for (const s of all())
      for (const p of ['new', 'claimed', 'practising', 'proven', 'fading'] as const) {
        const text = `${proofLabel(s, p)} ${evidenceLine(s, p)} ${tagsFor(s, p).map((t) => t.text).join(' ')}`
        expect(text).not.toMatch(/You said so|Practising|Review due/)
      }
  })
  it('a claim reads Not started, and the claim lives in the evidence line', () => {
    expect(PROOF_WORD.claimed).toBe('Not started')
    expect(evidenceLine({ ...base, proof: 'claimed' })).toBe('You said you know it. Not tested yet.')
    expect(actionLabel(base, 'claimed')).toBe('Test it out')
  })
  it('fills the evidence line from the tally', () => {
    expect(evidenceLine(card('recursion'))).toBe('Proven in August. 2 of 4 since.')
    expect(evidenceLine(card('bst'))).toBe('1 of 2 right, 1 with a hint.')
    expect(evidenceLine(card('arrays'))).toBe('5 of 5 without hints. Strong evidence.')
  })
})

describe('levels (MOD-01, MOD-03)', () => {
  it('shows the word and the level together', () => {
    expect(proofLabel(card('arrays'))).toBe('Proven · Intermediate')
    expect(proofLabel({ ...base, proof: 'proven', advanced: true })).toBe('Proven · Advanced')
    expect(proofLabel(card('graphs'))).toBe('Not started')
    expect(proofLabel(card('bst'))).toBe('In progress · Beginner')
  })
  it('In progress is Beginner, Proven is Intermediate, a claim has no level', () => {
    expect(levelOf(base, 'practising')).toBe('Beginner')
    expect(levelOf(base, 'proven')).toBe('Intermediate')
    expect(levelOf(base, 'claimed')).toBeNull()
  })
  it('a core card proven at Intermediate says its goal asks for Advanced', () => {
    expect(asksFor(card('arrays'))).toBe('Goal asks for Advanced')
    expect(asksFor({ ...base, weight: 'support', proof: 'proven' })).toBeNull()
  })
})

describe('honest cards where code cannot test (MOD-06, DAT-02)', () => {
  it('an uncheckable card offers a teach-back, never a level', () => {
    const s = card('project')
    expect(testable(s)).toBe(false)
    expect(evidenceLine(s)).toBe('No test for this yet. Teach it back in two lines?')
    expect(levelOf(s, 'proven')).toBeNull()
  })
  it('a read-only card says so and stays out of readiness', () => {
    const s = card('gtm')
    expect(proofLabel(s)).toBe('Read only')
    expect(evidenceLine(s)).toBe('Read only: no test yet')
    const before = readinessOf('pm')
    s.proof = 'proven'
    expect(readinessOf('pm')).toBe(before)
    s.proof = 'new'
  })
  it('a claim adds nothing to readiness (PRN-01)', () => {
    const s = card('graphs')
    const before = readiness()
    s.proof = 'claimed'
    expect(readiness()).toBe(before)
    s.proof = 'new'
  })
})

describe('card tags', () => {
  it('counts the cards a card opens, and the past papers', () => {
    const texts = tagsFor(card('graphs')).map((t) => t.text)
    expect(texts).toContain('Opens 2 cards')
    expect(texts).toContain('In 6 of our 10 past papers')
  })
  it('never shows more than three', () => {
    for (const s of all()) expect(tagsFor(s).length).toBeLessThanOrEqual(3)
  })
})

describe('the evidence line follows the state (MOD-08)', () => {
  it('a state change drops the old tally, so the line never lies', async () => {
    const { setProof } = await import('@/base/journey')
    const s = card('recursion')
    setProof('recursion', 'proven', '3 of 3 on the test-out')
    expect(evidenceLine(s)).toBe('3 of 3 on the test-out.')
    expect(evidenceLine(s)).not.toMatch(/2 of 4/)
    s.proof = 'fading'
    s.tally = { right: 2, total: 4, month: 'August' }
  })
})
