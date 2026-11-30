import { afterEach, describe, expect, it } from 'vitest'
import { INKS, PLANTED, SHEET_INPUTS, SPRINT, canvasChecks, compareGhost, ghost, keepBest, padChecks, resultLine, sheetChecks, sheetTruth, sprintItems, sprintScore } from './studio'

afterEach(() => (ghost.best = null))

describe('Game: M21 sprint', () => {
  const items = sprintItems(19)
  it('80 items, the same set for the same seed, four distinct options with the answer among them', () => {
    expect(items).toHaveLength(SPRINT.items)
    expect(sprintItems(19)).toEqual(items)
    for (const it of items) {
      expect(new Set(it.options).size).toBe(4)
      expect(it.options).toContain(it.right)
      expect(Number.isInteger(it.right)).toBe(true)
    }
  })
  it('+1 right, −1 wrong, nothing for an item not reached', () => {
    const picks = [items[0]!.right, items[1]!.options.find((o) => o !== items[1]!.right)!, null]
    expect(sprintScore(items, picks)).toEqual({ right: 1, wrong: 1, reached: 2, score: 0 })
  })
  it('R-159: the ghost is your best, compared after', () => {
    expect(compareGhost({ score: 20 }, ghost.best)).toMatch(/first run/)
    keepBest({ score: 20, reached: 30 }, 1)
    expect(compareGhost({ score: 25 }, ghost.best)).toBe('New best, 5 past your ghost.')
    expect(compareGhost({ score: 12 }, ghost.best)).toBe('8 behind your best of 20.')
    keepBest({ score: 12, reached: 30 }, 2)
    expect(ghost.best!.score).toBe(20)
  })
  it('R-151: the result line names no question or answer', () => {
    const picks = items.map((x, i) => (i < 25 ? x.right : null))
    const line = resultLine(19, items, picks)
    expect(line).toBe('Plux sprint, day 19: 25 (25 right, 0 wrong) in 8 min ■■▣·····')
    for (const x of items.slice(0, 25)) expect(line).not.toContain(`${x.a} ${x.op}`)
  })
})

describe('Sheet: M16 unit economics', () => {
  const v = { price: 199, cost: 59, cac: 900, churn: 8 }
  const t = sheetTruth(v)
  it('code works out every cell', () => {
    expect(t.margin).toBe(140)
    expect(t.life).toBe(12.5)
    expect(t.ltv).toBe(1750)
    expect(t.payback).toBeCloseTo(6.43, 2)
    expect(t.ratio).toBeCloseTo(1.94, 2)
  })
  it('passes rounded answers, fails a wrong cell, and wants a reason for every assumption', () => {
    const typed = { margin: 140, life: 12.5, ltv: 1750, payback: 6.4, ratio: 1.9 }
    const bare = sheetChecks(SHEET_INPUTS, typed)
    expect(bare.filter((c) => !c.pass).map((c) => c.id)).toEqual(['why'])
    const stated = SHEET_INPUTS.map((i) => ({ ...i, why: 'From the pricing page test' }))
    expect(sheetChecks(stated, typed).every((c) => c.pass)).toBe(true)
    expect(sheetChecks(stated, { ...typed, ltv: 140 * 8 }).find((c) => c.id === 'ltv')!.note).toBe('Works out to 1750')
  })
})

describe('Canvas: M12 fix this screen', () => {
  it('the planted screen fails all four checks', () => expect(canvasChecks(PLANTED).filter((c) => c.pass)).toHaveLength(0))
  it('each fix is measured', () => {
    const fixed = canvasChecks({ ...PLANTED, bodyInk: INKS[2]!, buttonH: 44, gap: 16, secondary: 'link' })
    expect(fixed.every((c) => c.pass)).toBe(true)
    expect(canvasChecks({ ...PLANTED, bodyInk: INKS[1]! }).find((c) => c.id === 'contrast')!.pass).toBe(true) // #767676 is 4.54:1
  })
})

describe('Pad: answer writing', () => {
  const para = (n: number, s: string) => Array.from({ length: n }, () => s).join(' ')
  it('checks the limit, the shape and what the question asks', () => {
    const good = [para(8, 'A quiz helps memory a lot.'), para(8, 'However the stress adds up fast.'), para(8, 'Overall I would keep it, short.')].join('\n\n')
    const c = padChecks(good)
    expect(c.find((x) => x.id === 'limit')!.note).toBe('144 words')
    expect(c.every((x) => x.pass)).toBe(true)
    expect(padChecks(good.replace(/\n\n/g, ' ')).find((x) => x.id === 'shape')!.pass).toBe(false)
  })
})
