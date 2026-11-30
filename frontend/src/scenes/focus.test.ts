import { describe, expect, it } from 'vitest'
import { LEAD, focusIds, focusTimeline, parseFocus, stripFocus } from './focus'
import { STOCK } from './stock'
import { validateScene } from './validate'

describe('focus tags (R-044)', () => {
  it('strip out of what is said and written', () => {
    const f = parseFocus('Smaller goes [[n3]]left, bigger goes [[n10]]right.')
    expect(f.plain).toBe('Smaller goes left, bigger goes right.')
    expect(f.at).toEqual([null, null, 'n3', null, null, 'n10'])
    expect(stripFocus('no tags here')).toBe('no tags here')
    expect(focusIds('a [[b0]]x [[b2]]y')).toEqual(['b0', 'b2'])
  })

  it('the pencil leaves for a part before its word, and has the whole lead to settle', () => {
    const say = 'Smaller goes [[n3]]left, bigger goes [[n10]]right.'
    const ev = focusTimeline(say)
    const { at } = parseFocus(say)
    at.forEach((id, i) => {
      if (!id) return
      const point = ev.find((e) => e.kind === 'point' && e.id === id)!
      const word = ev.find((e) => e.kind === 'word' && e.i === i)!
      expect(ev.indexOf(point)).toBeLessThan(ev.indexOf(word))
      expect(word.t - point.t).toBeGreaterThanOrEqual(LEAD)
    })
  })

  it('a tag naming a part the scene doesn’t have is rejected', () => {
    const bst = STOCK.find((s) => s.card === 'bst')!
    const bad = { ...bst, beats: bst.beats.map((b, i) => (i === 0 ? { ...b, say: 'Look at [[n99]]this.' } : b)) }
    const r = validateScene(bad)
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.errors.join(' ')).toMatch(/n99/)
  })

  it('stock scenes that use tags still pass, and at least one does', () => {
    const tagged = STOCK.filter((s) => s.beats.some((b) => focusIds(b.say).length))
    expect(tagged.length).toBeGreaterThan(0)
    for (const s of tagged) expect(validateScene(s).ok).toBe(true)
  })
})
