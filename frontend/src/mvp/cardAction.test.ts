import { describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { ART, artFor } from './ChalkArt'
import { cardAction } from './cardAction'

const all = Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => [...b.skills, b.more])

describe('card art and actions (review K1-K4)', () => {
  it('every card on both journeys has a chalk drawing of its own idea', () => {
    for (const s of all) expect(ART[artFor(s.id, s.art)], s.id).toBeTruthy()
    // Different ideas get different drawings: only the shared ones (a first version, a mock pitch, an extra mock) repeat.
    expect(new Set(all.map((s) => artFor(s.id))).size).toBeGreaterThanOrEqual(all.length - 4)
  })
  it('every drawing picks out exactly one piece for Proven', () => {
    for (const [k, strokes] of Object.entries(ART)) expect(strokes.filter((x) => x.hi).length, k).toBe(1)
  })
  it('the chip is a verb and a cost, and only due or started cards need it on a phone', () => {
    const tree = all.find((s) => s.id === 'bst')!
    expect(cardAction(tree, 'fading')).toMatchObject({ verb: 'Review', cost: '2 min', due: true, needs: true })
    expect(cardAction(tree, 'practising')).toMatchObject({ verb: 'Continue', cost: '3 of 5', needs: true })
    expect(cardAction(tree, 'new')).toMatchObject({ verb: 'Start', cost: '6 min', needs: false })
    expect(cardAction(tree, 'proven')).toMatchObject({ verb: 'Keep fresh', cost: '1 min', needs: false })
    const locked = all.find((s) => s.id === 'balancing')!
    expect(cardAction(locked, 'new')).toMatchObject({ verb: 'Open', cost: '⚡120' })
  })
})
