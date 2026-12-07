import { describe, expect, it } from 'vitest'
import { edgeOf, gather, hush, hushed, STEP } from './edgeStep'

describe('the edge step', () => {
  it('scrolls the page first: no edge until the very end or the very top', () => {
    expect(edgeOf(400, 900, 2000)).toBe(null)
    expect(edgeOf(1100, 900, 2000)).toBe('next')
    expect(edgeOf(0, 900, 2000)).toBe('prev')
  })
  it('a page too short to scroll is at its end', () => {
    expect(edgeOf(0, 900, 800)).toBe('next')
  })
  it('a flick past the edge adds up, and a pause starts it again', () => {
    let acc = gather(0, 0, 1000, 100)
    acc = gather(acc, 1000, 1030, 80)
    expect(acc).toBeGreaterThanOrEqual(STEP.need)
    expect(gather(acc, 1030, 1030 + STEP.decay + 1, 40)).toBe(40)
  })
  it('swallows leftover wheel after a step, extends while it keeps coming, and ends at the cap', () => {
    hush(1000)
    expect(hushed(1100)).toBe(true)
    expect(hushed(1000 + STEP.hush - 50)).toBe(true)
    expect(hushed(1000 + STEP.hush + 100)).toBe(true)
    let t = 1000 + STEP.hush + 100
    while (t < 1000 + STEP.hushCap - 100) { t += 100; hushed(t) }
    expect(hushed(1000 + STEP.hushCap + 1)).toBe(false)
    expect(hushed(5000)).toBe(false)
  })
})
