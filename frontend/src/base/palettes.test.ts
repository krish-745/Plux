import { describe, expect, it } from 'vitest'
import { PALETTES, rgbOf } from './palettes'

type RGB = [number, number, number]
const lum = (c: RGB) => {
  const [r, g, b] = c.map((v) => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
  }) as RGB
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contrast = (a: RGB, b: RGB) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x) as [number, number]
  return (hi + 0.05) / (lo + 0.05)
}
const over = (top: RGB, alpha: number, under: RGB) => top.map((v, i) => v * alpha + under[i]! * (1 - alpha)) as RGB

describe.each(PALETTES.map((p) => [p.id, p] as const))('%s', (_, p) => {
  it('keeps text readable', () => {
    expect(contrast(rgbOf(p.accentInk), rgbOf(p.accent))).toBeGreaterThanOrEqual(4.5)
    expect(contrast(rgbOf(p.paper), rgbOf(p.row))).toBeGreaterThanOrEqual(7)
    expect(contrast(over(rgbOf(p.paper), 0.72, rgbOf(p.row)), rgbOf(p.row))).toBeGreaterThanOrEqual(4.5)
  })
  it('keeps card titles readable', () => {
    for (const [fill, ink] of Object.values(p.cards)) expect(contrast(rgbOf(ink), rgbOf(fill))).toBeGreaterThanOrEqual(3)
  })
  it('keeps text readable on its own card stock', () => {
    for (const fill of p.stock ?? []) expect(contrast(rgbOf(p.paper), rgbOf(fill))).toBeGreaterThanOrEqual(7)
  })
  it('runs the sky from dark to light', () => {
    const l = p.sky.map((c) => lum(rgbOf(c)))
    expect([...l].sort((a, b) => a - b)).toEqual(l)
  })
})
