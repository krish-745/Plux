import { describe, expect, it } from 'vitest'
import { journey } from '../journey'
import { cardOf, detailOf, proofOf } from './fromJourney'

const all = Object.values(journey.personas).flatMap((p) => p.branches.flatMap((b) => [...b.skills, b.more]))

describe('journey skills become cards', () => {
  it('every goal skill finds a card with art', () => {
    const missing = all.filter((s) => !s.price && !cardOf(s).art).map((s) => s.id)
    expect(missing).toEqual([])
  })
  it('a claim is never proven and advanced needs the badge', () => {
    expect(proofOf({ proof: 'claimed' })).toBe('new')
    expect(proofOf({ proof: 'proven' })).toBe('proven')
    expect(proofOf({ proof: 'proven', advanced: true })).toBe('advanced')
  })
  it('the card shows the student’s own score', () => {
    const arrays = all.find((s) => s.id === 'arrays')!
    expect(detailOf(arrays).foot[0]).toEqual(['Score', '5 of 5'])
  })
})
