import { describe, expect, it } from 'vitest'
import { COLS, ROWS, fillAt, pathsOf, patternOf, tintOf, type Stage } from './cardArt'

const ids = ['market-sizing', 'unit-economics', 'pricing', 'interviews', 'a', 'b', 'c']

describe('card pattern', () => {
  it('is the same every time for the same id', () => {
    for (const id of ids) expect(patternOf(id).cells).toEqual(patternOf(`${id}`).cells)
  })

  it('is mirrored on both axes', () => {
    for (const id of ids) {
      const c = patternOf(id).cells
      for (let y = 0; y < ROWS; y++)
        for (let x = 0; x < COLS; x++) {
          expect(c[y * COLS + x]).toBe(c[y * COLS + (COLS - 1 - x)])
          expect(c[y * COLS + x]).toBe(c[(ROWS - 1 - y) * COLS + x])
        }
    }
  })

  it('differs between cards, and is never empty', () => {
    const seen = new Set(ids.map((id) => patternOf(id).cells.join('')))
    expect(seen.size).toBe(ids.length)
    for (const id of ids) expect(patternOf(id).cells.filter(Boolean).length).toBeGreaterThan(12)
  })

  it('a re-roll changes the draw but not the tint', () => {
    expect(patternOf('pricing', 1).cells).not.toEqual(patternOf('pricing').cells)
    expect(patternOf('pricing', 1).tint).toBe(tintOf('pricing'))
  })

  it('every proof state draws differently, by shape, not colour alone', () => {
    const stages: Stage[] = ['proven', 'practising', 'fading', 'new', 'claimed', 'locked']
    const p = patternOf('market-sizing')
    const drawn = stages.filter((s) => s !== 'locked').map((s) => JSON.stringify(pathsOf(p, s)))
    expect(new Set(drawn).size).toBe(drawn.length)
    /* practising is half: outlined above the middle, solid below */
    expect(fillAt('practising', 0)).toBe('outline')
    expect(fillAt('practising', COLS * (ROWS - 1))).toBe('solid')
  })
})
