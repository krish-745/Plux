import { describe, expect, it } from 'vitest'
import { BEAT, CAP_LINE, blockingRule, dockMode, tokens, toolStep } from './dock'
import { reply } from './professor'

describe('the dock turn', () => {
  it('reads its mode from an unsaved flag, and falls back to offline only when the browser says so', () => {
    expect(dockMode('', true)).toBe('live')
    expect(dockMode('?dev&dock=cap', true)).toBe('cap')
    expect(dockMode('?dock=nonsense', true)).toBe('live')
    expect(dockMode('', false)).toBe('offline')
    expect(dockMode('?dock=slow', false)).toBe('slow')
  })

  it('names the tool step with the reply’s own count', () => {
    const r = reply('what should I improve?')
    expect(r.kind).toBe('cards')
    if (r.kind !== 'cards') return
    expect(toolStep(r).done).toContain(String(r.cards.length))
  })

  it('a blocked request names its rule and offers the nearest option (R-011)', () => {
    const r = reply('plan 30 credits this semester')
    expect(r.kind).toBe('decline')
    const rule = blockingRule(r)
    expect(rule?.id).toMatch(/^R-/)
    expect(r.text).toMatch(/nearest/i)
    expect(toolStep(r).done).toBe('A rule says no')
  })

  it('streams words that join back to the exact reply', () => {
    const text = 'Three cards need work. Each one says why.'
    expect(tokens(text).join('')).toBe(text)
    expect(tokens('')).toEqual([])
  })

  it('code takes over well inside the 12 s budget (R-012), and the first words land under 2 s (R-042)', () => {
    expect(BEAT.giveUp + BEAT.land).toBeLessThan(12000)
    expect(BEAT.tool + BEAT.land + BEAT.word * 8).toBeLessThan(2000)
    expect(BEAT.patience).toBeLessThan(BEAT.giveUp)
  })

  it('uses the cap line word for word (R-271)', () => {
    expect(`${CAP_LINE.title} ${CAP_LINE.body}`).toBe('Out of words for today. Your plan still works. Open it?')
  })
})
