import { describe, expect, it } from 'vitest'
import { CASES, checks, dependents, editable, evaluate, show, startCells, verdictOf, worth, truthOf } from './sheet-model'

const base = () => startCells(CASES.founder)

describe('Studio sheet', () => {
  it('works formulas out from the cells they read', () => {
    const v = evaluate({ ...base(), B8: '=B2-B3', B9: '=100/B5', B10: '=B8*B9', B11: '=B4/B8', B12: '=B10÷B4' })
    expect(v.B8).toBe(140)
    expect(v.B9).toBe(12.5)
    expect(v.B10).toBe(1750)
    expect(v.B11).toBeCloseTo(6.43, 2)
    expect(v.B12).toBeCloseTo(1.94, 2)
  })

  it('says what went wrong, the way a sheet does', () => {
    expect(evaluate({ ...base(), B5: '0', B9: '=100/B5' }).B9).toEqual({ err: '#DIV/0!' })
    expect(evaluate({ ...base(), B8: '=B2-A2' }).B8).toEqual({ err: '#VALUE!' })
    expect(evaluate({ ...base(), B8: '=B9', B9: '=B8' }).B8).toEqual({ err: '#CYCLE!' })
    expect(evaluate({ ...base(), B8: '=B2-' }).B8).toEqual({ err: '#ERROR!' })
    expect(evaluate({ ...base(), B8: '=Z99' }).B8).toEqual({ err: '#REF!' })
  })

  it('marks against the student’s own assumptions, so a changed price is still right', () => {
    const cells = { ...base(), B2: '299', B8: '=B2-B3', B9: '12.5', B10: '=B8*B9', B11: '=B4/B8', B12: '=B10/B4' }
    const c = checks(cells, evaluate(cells))
    expect(c.slice(0, 5).every((x) => x.pass)).toBe(true)
    expect(c.find((x) => x.id === 'verdict')!.tried).toBe(false)
  })

  it('wants a reason of three words for each assumption, and a verdict that follows the numbers', () => {
    const cells = { ...base(), C2: 'Two rivals charge this', C3: 'Server bill per user', C4: 'Ad cost per signup', C5: 'Same as the rivals', B14: 'No' }
    const c = checks(cells, evaluate(cells))
    expect(c.find((x) => x.id === 'why')!.pass).toBe(true)
    expect(worth(truthOf(evaluate(cells)))).toBe(false)
    expect(c.find((x) => x.id === 'verdict')!.pass).toBe(true)
    expect(verdictOf('yes, worth it')).toBe(true)
    expect(verdictOf('maybe')).toBe(null)
  })

  it('gives each goal its own case, and the backend one is worth it', () => {
    const v = evaluate(startCells(CASES.backend))
    expect(worth(truthOf(v))).toBe(true)
    expect(worth(truthOf(evaluate(startCells(CASES.quant))))).toBe(false)
  })

  it('finds every cell a change ripples to, by distance', () => {
    const cells = { ...base(), B8: '=B2-B3', B10: '=B8*B9', B11: '=B4/B8', B12: '=B10/B4' }
    expect(dependents(cells, 'B2')).toEqual({ B8: 1, B10: 2, B11: 2, B12: 3 })
  })

  it('only lets the student type where the work is', () => {
    expect(editable('B8')).toBe(true)
    expect(editable('A8')).toBe(false)
    expect(editable('C8')).toBe(false)
    expect(editable('C3')).toBe(true)
    expect(show(1750, '₹')).toBe('₹1,750')
    expect(show(-3, '×')).toBe('−3×')
  })
})
