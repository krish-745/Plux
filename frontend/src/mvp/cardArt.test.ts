import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { PERSONAS } from '@/base/journey'
import { ART, artUrl, stageOf, tintOf } from './cardArt'

describe('card art', () => {
  it('every art a skill uses has a built devault loop and its poster', () => {
    for (const a of ART) {
      const u = artUrl(a)
      expect(existsSync(join('public', u.mp4)), u.mp4).toBe(true)
      expect(existsSync(join('public', u.poster)), u.poster).toBe(true)
    }
  })

  it('every skill in the sample data draws a known art', () => {
    const arts = new Set<string>()
    for (const p of Object.values(PERSONAS)) for (const b of p.branches) for (const s of [...b.skills, b.more]) arts.add(s.art)
    expect(arts.size).toBeGreaterThan(10)
    for (const a of arts) expect(ART as readonly string[]).toContain(a)
  })

  it('a card keeps its tint, and neighbours are spread across tints', () => {
    expect(tintOf('arrays')).toBe(tintOf('arrays'))
    const seen = new Set(['arrays', 'recursion', 'search-trees', 'graphs', 'scheduling', 'databases', 'networks'].map(tintOf))
    expect(seen.size).toBeGreaterThan(2)
  })

  it('a priced card not yet started is locked; nothing else is', () => {
    expect(stageOf({ price: 120 }, 'new')).toBe('locked')
    expect(stageOf({ price: 120 }, 'practising')).toBe('practising')
    expect(stageOf({}, 'new')).toBe('new')
  })
})
