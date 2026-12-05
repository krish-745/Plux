import { describe, expect, it } from 'vitest'
import { Spring, stepAll } from './spring'
import { FOIL, drift, foilAt, foilIn, hoverTilt, lean } from './foil'

describe('Spring', () => {
  it('settles on its target', () => {
    const s = new Spring(0, 0.55, 0.22)
    s.to = 100
    for (let i = 0; i < 120; i++) stepAll([s], 1 / 60)
    expect(s.x).toBeCloseTo(100, 1)
    expect(s.still()).toBe(true)
  })
  it('overshoots once with bounce, never with none', () => {
    const peak = (bounce: number) => {
      const s = new Spring(0, 0.55, bounce)
      s.to = 100
      let most = 0
      for (let i = 0; i < 120; i++) (stepAll([s], 1 / 60), (most = Math.max(most, s.x)))
      return most
    }
    expect(peak(0.22)).toBeGreaterThan(100)
    expect(peak(0)).toBeLessThanOrEqual(100.001)
  })
  it('stays stable on a slow frame', () => {
    const s = new Spring(0, 0.1, 0)
    s.to = 1
    stepAll([s], 0.05)
    expect(Number.isFinite(s.x)).toBe(true)
    expect(Math.abs(s.x)).toBeLessThan(2)
  })
})

describe('tilt and foil', () => {
  it('a centred pointer is a flat card with the light in the middle', () => {
    const t = hoverTilt(0.5, 0.5)
    expect(t.rx).toBeCloseTo(0)
    expect(t.ry).toBeCloseTo(0)
    expect(foilAt(t.rx, t.ry)).toEqual({ px: 50, py: 50, hyp: 0 })
  })
  it('the top-right corner tips the card back and to the right, and moves the light there', () => {
    const t = hoverTilt(1, 0)
    expect(t).toEqual({ rx: 18, ry: 20 })
    const f = foilAt(t.rx, t.ry)
    expect(f.px).toBeGreaterThan(50)
    expect(f.py).toBeLessThan(50)
    expect(f.hyp).toBeGreaterThan(0.9)
  })
  it('the foil never leaves the card and is off until it is let in', () => {
    const f = foilAt(90, -90)
    expect(f.px).toBe(0)
    expect(f.py).toBe(0)
    expect(foilAt(20, 20, 0)).toEqual({ px: 50, py: 50, hyp: 0 })
  })
  it('the foil waits 0.2 s after landing and is in just after 0.7 s', () => {
    expect(foilIn(0.1)).toBe(0)
    expect(foilIn(0.45)).toBeCloseTo(0.5)
    expect(foilIn(0.71)).toBe(1)
  })
  it('a flying card leans with its speed, within limits', () => {
    expect(lean(0, -2000)).toEqual({ rx: 8, ry: 0 })
    expect(lean(5000, 0).ry).toBe(12)
  })
  it('a resting card stops drifting by itself', () => {
    const d = drift(1.3, 5)
    expect(d.y).toBe(0)
    expect(d.rx).toBe(0)
    expect(d.ry).toBe(0)
  })
  it('only a proven card is foil all over; a claimed one has none', () => {
    expect(FOIL.proven).toBe('full')
    expect(FOIL.practising).toBe('art')
    expect(FOIL.claimed).toBe('none')
    expect(FOIL.new).toBe('none')
  })
})
