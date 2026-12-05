import { describe, expect, it } from 'vitest'
import { contours } from './cut'

/* The knockout traces the silhouette, not its pixels: a straight edge comes out straight, between samples. */
describe('contours', () => {
  const G = 20
  /* a 10×8 block, its top edge half-covered (alpha 128 on row 5) */
  const a = new Uint8ClampedArray(G * G)
  for (let y = 5; y < 13; y++) for (let x = 4; x < 14; x++) a[y * G + x] = y === 5 ? 192 : 255
  const loops = contours(a, G)
  it('finds one closed loop', () => expect(loops).toHaveLength(1))
  it('keeps the top edge straight, placed between samples', () => {
    const l = loops[0]!
    const ys: number[] = []
    for (let i = 0; i < l.length; i += 2) if (l[i]! > 6 && l[i]! < 12 && l[i + 1]! < 8) ys.push(l[i + 1]!)
    expect(ys.length).toBeGreaterThan(4)
    expect(Math.max(...ys) - Math.min(...ys)).toBeLessThan(1e-9)
    expect(ys[0]).toBeGreaterThan(5)
    expect(ys[0]).toBeLessThan(5.5)
  })
})
