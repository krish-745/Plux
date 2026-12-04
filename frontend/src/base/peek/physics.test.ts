import { describe, expect, it } from 'vitest'
import { PEEK, ease, pullSpring, ride, slope, springRun, trend } from './physics'

describe('the rubber band', () => {
  it('starts at zero, rises with the pull and never reaches the wall', () => {
    expect(ease(0, 800)).toBe(0)
    expect(ease(100, 800)).toBeGreaterThan(0)
    expect(ease(100, 800)).toBeLessThan(ease(400, 800))
    expect(ease(1e6, 800)).toBeLessThan(800)
  })
  it('is flat under reduced motion', () => expect(ease(300, 800, true)).toBe(0))
  it('has the slope of its own curve', () => {
    const h = 0.01
    const numeric = (ease(200 + h, 800) - ease(200 - h, 800)) / (2 * h)
    expect(slope(200, 800)).toBeCloseTo(numeric, 4)
  })
})

describe('the pull spring', () => {
  it('settles on its target', () => {
    let s = { x: 300, v: 0 }
    for (let i = 0; i < 200; i++) s = pullSpring(s.x, s.v, 0, 1 / 60)
    expect(Math.abs(s.x)).toBeLessThan(0.01)
  })
  it('does nothing when it already rests there', () => expect(pullSpring(5, 0, 5, 0.016)).toEqual({ x: 5, v: 0 }))
})

describe('the flick classifier', () => {
  it('reads a rising burst as a push', () => {
    const ticks = [{ t: 0, a: 2 }, { t: 100, a: 4 }, { t: 160, a: 10 }, { t: 180, a: 12 }]
    const r = trend(ticks, 180)
    expect(r.settled).toBe(true)
    expect(r.ratio).toBeGreaterThan(1.3)
  })
  it('reads a falling tail as momentum', () => {
    const ticks = [{ t: 0, a: 30 }, { t: 60, a: 20 }, { t: 120, a: 8 }, { t: 160, a: 3 }]
    expect(trend(ticks, 180).ratio).toBeLessThan(0.85)
  })
  it('compares the last two events while there is no history yet', () => {
    expect(trend([{ t: 0, a: 4 }, { t: 10, a: 8 }], 10)).toEqual({ ratio: 2, settled: false })
  })
})

describe('the commit spring run', () => {
  it('ends at 1 over 9/rate seconds, rising all the way', () => {
    const run = springRun(600, 0, PEEK.RISE_RATE)
    expect(run.steps).toHaveLength(49)
    expect(run.steps[0]).toBe(0)
    expect(run.steps[48]).toBe(1)
    expect(run.ms).toBeCloseTo(600, 5)
    for (let i = 1; i < run.steps.length; i++) expect(run.steps[i]!).toBeGreaterThanOrEqual(run.steps[i - 1]!)
  })
  it('carries the push: a faster start is further along at the same moment', () => {
    expect(springRun(600, 4000, 15).steps[4]!).toBeGreaterThan(springRun(600, 0, 15).steps[4]!)
  })
  it('says when half the way is left, sooner for a faster start', () => {
    expect(springRun(600, 4000, 15).within(300)).toBeLessThan(springRun(600, 0, 15).within(300))
  })
})

it('rides a centred element', () => expect(ride(12)).toBe('-50% calc(-50% + 12.00px)'))
