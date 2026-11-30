import { describe, expect, it } from 'vitest'
import { LEAD_MS, WORD_MS, lintFocus, parseFocus, plain, pointPlan } from './focus'
import { STOCK } from './stock'
import { componentOf } from './components'

describe('focus tags (BRD-22, 04b §A.4)', () => {
  it('strips the tags and keeps the words', () => {
    const { text, tags } = parseFocus('Smaller goes <f ref="n3">left</f>, bigger goes <f ref="n10">right</f>.')
    expect(text).toBe('Smaller goes left, bigger goes right.')
    expect(tags.map((t) => [t.ref, t.word])).toEqual([['n3', 2], ['n10', 5]])
  })
  it('the pointer leaves 150 ms before its word', () => {
    const { tags } = parseFocus('At every node smaller keys go <f ref="n3">left</f>.')
    expect(pointPlan(tags)[0]!.at).toBe(6 * WORD_MS - LEAD_MS)
  })
  it('never schedules before the line starts', () => {
    expect(pointPlan(parseFocus('<f ref="a">Here</f> it is.').tags)[0]!.at).toBe(0)
  })
  it('a tag mid-word belongs to that word', () => {
    expect(parseFocus('the re<f ref="x">cursion</f> case').tags[0]!.word).toBe(1)
  })
  it('a line with no tags is unchanged', () => {
    expect(plain('No tags here.')).toBe('No tags here.')
  })
  it('lints refs, counts and secrets (L2, L4, L6)', () => {
    const ids = new Set(['a', 'b', 'c'])
    expect(lintFocus('Look <f ref="a">here</f>.', ids)).toEqual([])
    expect(lintFocus('Look <f ref="z">here</f>.', ids)[0]).toMatch(/isn’t on the board/)
    expect(lintFocus('<f ref="a">one</f> <f ref="b">two</f>.', ids)).toContain('more than one focus tag in one clause')
    expect(lintFocus('<f ref="a">x</f>, <f ref="b">y</f>, <f ref="c">z</f>.', ids)).toContain('more than two focus tags in one sentence')
    expect(lintFocus('Look <f ref="a">here</f>.', ids, new Set(['a']))[0]).toMatch(/gives the answer away/)
  })
  it('every stock scene’s tags pass the lint', () => {
    for (const s of Object.values(STOCK)) {
      const parts = componentOf<unknown>(s.kind).parts(s.data as never)
      const ids = new Set(parts.map((p) => p.id))
      const secret = new Set(parts.filter((p) => p.secret || p.t === 'slot').map((p) => p.id))
      for (const b of s.beats) expect(lintFocus(b.say, ids, secret), `${s.card}: ${b.say}`).toEqual([])
    }
  })
  it('at least two stock lessons point before they name', () => {
    const tagged = Object.values(STOCK).filter((s) => s.beats.some((b) => parseFocus(b.say).tags.length))
    expect(tagged.length).toBeGreaterThanOrEqual(2)
  })
})
