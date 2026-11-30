import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { PERSONAS } from '@/base/journey'
import { ART, artShift, artUrl, cardArtOf, stageOf, tintOf } from './cardArt'

describe('card art', () => {
  it('every art a skill uses has a built devault loop and its poster', () => {
    for (const a of ART) {
      const u = artUrl(a)
      expect(existsSync(join('public', u.mp4)), u.mp4).toBe(true)
      expect(existsSync(join('public', u.poster)), u.poster).toBe(true)
    }
  })

  it('every skill of every persona has its own card picture, and it is a built loop', () => {
    const seen = new Map<string, string>()
    for (const p of Object.values(PERSONAS))
      for (const b of p.branches)
        for (const s of [...b.skills, b.more]) {
          const a = cardArtOf(s)
          expect(ART as readonly string[], `${s.id} draws ${a}`).toContain(a)
          expect(seen.get(a), `${s.id} and ${seen.get(a)} share ${a}`).toBeUndefined()
          seen.set(a, s.id)
        }
    expect(seen.size).toBe(ART.length)
  })

  it('a card keeps its tint, and neighbours are spread across tints', () => {
    expect(tintOf('arrays')).toBe(tintOf('arrays'))
    const seen = new Set(['arrays', 'recursion', 'search-trees', 'graphs', 'scheduling', 'databases', 'networks'].map(tintOf))
    expect(seen.size).toBeGreaterThan(2)
  })

  it('every loop has a measured centring shift, and an unknown art falls back to the bolt', () => {
    for (const a of ART) {
      const [dx, dy] = artShift(a)
      expect(Math.abs(dx)).toBeLessThan(20)
      expect(Math.abs(dy)).toBeLessThan(10)
    }
    expect(artShift('nope')).toEqual(artShift('bolt'))
  })

  it('a priced card not yet started is locked; nothing else is', () => {
    expect(stageOf({ price: 120 }, 'new')).toBe('locked')
    expect(stageOf({ price: 120 }, 'practising')).toBe('practising')
    expect(stageOf({}, 'new')).toBe('new')
  })
})
