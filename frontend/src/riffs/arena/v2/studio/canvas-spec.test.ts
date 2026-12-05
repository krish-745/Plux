import { describe, expect, it } from 'vitest'
import { CHECKS, PLANTED, contrastOf, measure, nextStep } from './canvas-spec'

describe('Studio canvas checks', () => {
  it('fails every planted flaw', () => {
    const c = measure(PLANTED)
    expect(c).toHaveLength(CHECKS.length)
    expect(c.every((x) => !x.pass)).toBe(true)
  })

  it('passes when each flaw is fixed, measured on the spec', () => {
    const c = measure({ bodyInk: '#595959', buttonH: 44, gap: 16, secondary: 'link', error: true })
    expect(c.every((x) => x.pass)).toBe(true)
    expect(nextStep(c)).toMatch(/heuristic critique/)
  })

  it('measures contrast in code, not by label', () => {
    expect(contrastOf('#a3a3a3')).toBeLessThan(4.5)
    expect(contrastOf('#767676')).toBeGreaterThanOrEqual(4.5)
  })

  it('marks an untouched check as not tried, and says the first miss as a step', () => {
    const c = measure(PLANTED, new Set(['grid']))
    expect(c.find((x) => x.id === 'contrast')!.tried).toBe(false)
    expect(c.find((x) => x.id === 'grid')!.tried).toBe(true)
    expect(nextStep(c)).toMatch(/4\.5/)
  })
})
