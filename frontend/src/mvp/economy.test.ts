import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { SHOP, buy, cantBuy, collect, economy, lifetime, resetEconomy, tierAt, tierOf } from './economy'

const item = (id: string) => SHOP.find((x) => x.id === id)!
afterEach(() => {
  resetEconomy()
  journey.points = 340
})

describe('Chalk tiers (ECO-12)', () => {
  it('tier n needs 100 × n², tier 10 at 10,000, then a star every 2,000', () => {
    expect(tierOf(99).tier).toBe(0)
    expect(tierOf(100).tier).toBe(1)
    expect(tierOf(899).tier).toBe(2)
    expect(tierOf(900).tier).toBe(3)
    expect(tierAt(10)).toBe(10000)
    expect(tierOf(13999)).toMatchObject({ tier: 10, stars: 1 })
    expect(tierOf(860).toNext).toBe(40)
  })
  it('spending lowers the wallet, never the lifetime total or the tier', () => {
    journey.points = 340
    const before = lifetime()
    expect(buy(item('pack'), 3)).toBe(true)
    expect(journey.points).toBe(190)
    expect(lifetime()).toBe(before)
  })
})

describe('The shop (ECO-02)', () => {
  it('holds at most two freezes, one extra pack a week, and says how short you are', () => {
    journey.points = 1000
    expect(buy(item('freeze'), 0)).toBe(true)
    expect(cantBuy(item('freeze'), 0)).toBe('You hold 2 already')
    expect(buy(item('pack'), 1)).toBe(true)
    expect(cantBuy(item('pack'), 6)).toBe('Back next week')
    expect(cantBuy(item('pack'), 7)).toBeNull()
    journey.points = 10
    expect(cantBuy(item('hint'), 0)).toBe('5 short')
  })
})

describe('The stamp book (ECO-11)', () => {
  it('counts each stamp and pays nothing', () => {
    const p = journey.points
    collect('Beat your ghost')
    expect(economy.stamps['Beat your ghost']).toBe(1)
    expect(journey.points).toBe(p)
  })
})
