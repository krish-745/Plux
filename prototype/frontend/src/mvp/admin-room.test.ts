import { describe, expect, it } from 'vitest'
import { ruleWords } from './AdminCases'
import { labelParts } from './AdminDemo'

describe('admin demo room', () => {
  it('shows the rule without the engine source note (CONTRACT.md, open items)', () => {
    const rule = 'Not possible: remaining credits limited to 0 (the plan had 121). So these limits conflict with REMAINING_CREDITS. source: unsourced, needs confirmation. seed/rules has no minimum.'
    expect(ruleWords(rule)).toBe('Not possible: remaining credits limited to 0 (the plan had 121). So these limits conflict with REMAINING_CREDITS.')
    expect(ruleWords('A rule with no note.')).toBe('A rule with no note.')
  })
  it('splits a student label into programme and goal', () => {
    expect(labelParts('B.Tech Computer Science and Engineering year 2 · 8 h/week · goal: Product or founder')).toEqual({ programme: 'B.Tech Computer Science and Engineering year 2', goal: 'Product or founder' })
    expect(labelParts('')).toEqual({ programme: '', goal: undefined })
  })
})
