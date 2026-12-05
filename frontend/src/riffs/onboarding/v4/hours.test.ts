import { describe, expect, it } from 'vitest'
import { HOUR_LABELS, feedbackHoldMs, fracHour, hourFrac, snapHour } from './script'

describe('hours a week', () => {
  it('puts each label at the centre of its fifth, 1 h and 30 h at the ends', () => {
    expect(hourFrac(1)).toBe(0)
    expect(hourFrac(30)).toBe(1)
    HOUR_LABELS.forEach((h, k) => expect(hourFrac(h)).toBeCloseTo((k + 0.5) / 5))
  })
  it('reads back the hour it placed', () => {
    for (let h = 1; h <= 30; h++) expect(fracHour(hourFrac(h))).toBeCloseTo(h)
  })
  it('settles on whole hours, and onto a label within 0.75 h of it', () => {
    expect(snapHour(17.4)).toBe(17)
    expect(snapHour(18)).toBe(18)
    expect(snapHour(12.7)).toBe(12)
    expect(snapHour(19.3)).toBe(20)
    expect(snapHour(4)).toBe(4)
    expect(snapHour(0.2)).toBe(1)
    expect(snapHour(44)).toBe(30)
  })
})

describe('the last answer’s feedback', () => {
  it('stays 1.8 to 6 s, longer for longer text', () => {
    expect(feedbackHoldMs('Right.')).toBe(1800)
    expect(feedbackHoldMs('Not this time. The answer: O(n log n).')).toBeGreaterThan(1800)
    expect(feedbackHoldMs('x'.repeat(400))).toBe(6000)
  })
})
