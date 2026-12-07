// @vitest-environment happy-dom
import { beforeEach, describe, expect, it } from 'vitest'
import { CARD_H, CARD_W, STAGE_H, STAGE_W, arcPoint, loopSlots } from './Wheel'
import { wheelItems } from './Today'
import { act } from './state'
import { SCENARIOS } from './data'

/* The wheel loops without a seam: no card is ever on screen at both ends at once. Its loop (today's cards and the
   week's) must hold more than the visible arc, by at least a card, in every scenario. */
const R = 720
const PITCH = 72
const FADE_X = 48
const FADE_Y = 56
/* the arc length the stage shows, end to end */
const seen = 2 * R * Math.asin(STAGE_W / 2 / R)

/** How visible a card at arc distance a is, through the side and bottom fades (0 to 1). */
function visible(a: number) {
  const c = arcPoint(a)
  const t = (c.rot * Math.PI) / 180
  let best = 0
  for (let u = -0.5; u <= 0.5; u += 0.1)
    for (let v = -0.5; v <= 0.5; v += 0.1) {
      const x = c.x + u * CARD_W * Math.cos(t) - v * CARD_H * Math.sin(t)
      const y = c.y + u * CARD_W * Math.sin(t) + v * CARD_H * Math.cos(t)
      if (x < 0 || x > STAGE_W || y > STAGE_H) continue
      best = Math.max(best, Math.min(1, Math.min(x, STAGE_W - x) / FADE_X) * Math.min(1, (STAGE_H - y) / FADE_Y))
    }
  return best
}
function twice(n: number, cards = n) {
  for (let a0 = 0; a0 < PITCH; a0 += 1) {
    const ids = new Set<number>()
    for (let m = -20; m <= 20; m++) {
      if (visible(a0 + m * PITCH) <= 0.12) continue
      const id = ((m % n) + n) % n
      if (id >= cards) continue
      if (ids.has(id)) return true
      ids.add(id)
    }
  }
  return false
}

describe('the wheel loops the week without a seam', () => {
  beforeEach(() => act.scenario('normal'))
  it.each(SCENARIOS.map((s) => s.id))('%s', (sc) => {
    act.scenario(sc)
    const n = wheelItems().length
    expect(new Set(wheelItems().map((x) => x.id)).size).toBe(n)
    expect(n * PITCH).toBeGreaterThan(seen + CARD_W)
    expect(twice(n)).toBe(false)
  })
  it.each([1, 2, 3, 5, 8, 10, 11, 14])('a week of %i cards fills the loop with gaps, not repeats', (cards) => {
    const slots = loopSlots(cards)
    expect(slots).toBeGreaterThanOrEqual(cards)
    expect(slots * PITCH).toBeGreaterThan(seen + CARD_W)
    expect(twice(slots, cards)).toBe(false)
  })
  it('keeps today first, then the weekend, then Monday to Thursday', () => {
    const w = wheelItems()
    expect(w[0]!.when).toBeUndefined()
    const days = w.filter((x) => x.when).map((x) => x.day)
    expect(days.indexOf('Sun')).toBeLessThan(days.indexOf('Mon'))
    expect(days.at(-1)).toBe('Thu')
  })
})
