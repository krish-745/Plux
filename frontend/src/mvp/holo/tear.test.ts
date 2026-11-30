import { describe, expect, it } from 'vitest'
import { N, Y_MAX, Y_MIN, band, deepest, makeTear, mirror, poly, steer, yAt } from './tear'

/* a seeded stand-in for Math.random, so a tear is the same every run */
function seeded(seed: number) {
  let s = seed
  const next = () => ((s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296)
  return { rand: (a: number, b: number) => a + next() * (b - a), chance: next }
}

describe('a tear across the pack', () => {
  it('runs edge to edge in N segments and stays in its band, give or take its teeth', () => {
    for (let seed = 1; seed < 40; seed++) {
      const { rand, chance } = seeded(seed)
      const { jag, roll } = makeTear(rand, chance)
      expect(jag).toHaveLength(N + 1)
      expect(jag[0]![0]).toBe(0)
      expect(jag[N]![0]).toBe(100)
      for (const q of jag) {
        expect(q[1]).toBeGreaterThanOrEqual(Y_MIN - 1.7)
        expect(q[1]).toBeLessThanOrEqual(Y_MAX + 1.7)
      }
      expect(roll).toBeGreaterThanOrEqual(0.65)
      expect(roll).toBeLessThan(1.4)
    }
  })
  it('reads its height between points, and its mouth is its lowest point', () => {
    const { rand, chance } = seeded(3)
    const { jag } = makeTear(rand, chance)
    const mid = (jag[10]![0] + jag[11]![0]) / 2
    const y = yAt(jag, mid)
    expect(y).toBeGreaterThanOrEqual(Math.min(jag[10]![1], jag[11]![1]) - 0.5)
    expect(y).toBeLessThanOrEqual(Math.max(jag[10]![1], jag[11]![1]) + 0.5)
    expect(deepest(jag)).toBe(Math.max(...jag.map((q) => q[1])))
  })
  it('only the part not yet torn follows the hand', () => {
    const { rand, chance } = seeded(9)
    const { jag } = makeTear(rand, chance)
    const before = jag.map((q) => q[1])
    steer(jag, 0.5, 1, 0.5)
    for (let i = 0; i <= N / 2; i++) expect(jag[i]![1]).toBe(before[i])
    expect(jag[N]![1]).not.toBe(before[N])
  })
  it('a back face mirrors across, and a torn edge is a closed strip', () => {
    expect(mirror([[10, 5]])).toEqual([[90, 5]])
    const strip = band([[0, 10, 0, 0, 1, 0], [100, 12, 0, 0, 2, 0]], 1)
    expect(strip).toEqual([[0, 10], [100, 12], [100, 14], [0, 11]])
    expect(poly([[0, 0], [100, 50]])).toBe('polygon(0.00% 0.00%,100.00% 50.00%)')
  })
})
