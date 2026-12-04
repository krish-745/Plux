import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseFace, write } from './hand'

const face = parseFace(readFileSync(new URL('../../public/fonts/EMSTech.svg', import.meta.url), 'utf8'))

describe('hand', () => {
  it('reads every printable ASCII letter as strokes', () => {
    for (let c = 33; c < 127; c++) expect(face[String.fromCharCode(c)]?.paths.length, String.fromCharCode(c)).toBeGreaterThan(0)
  })
  it('is the same for the same seed and wobbles for another', () => {
    expect(write(face, 'Recursion', { seed: 3 })).toEqual(write(face, 'Recursion', { seed: 3 }))
    expect(write(face, 'Recursion', { seed: 4 }).strokes[0]!.d).not.toBe(write(face, 'Recursion', { seed: 3 }).strokes[0]!.d)
  })
  it('wraps on words inside the width', () => {
    const one = write(face, 'a function that calls itself on a smaller case', { size: 24 })
    const wrapped = write(face, 'a function that calls itself on a smaller case', { size: 24, width: 200 })
    expect(wrapped.height).toBeGreaterThan(one.height)
    expect(wrapped.width).toBeLessThanOrEqual(200)
    expect(wrapped.strokes.every((s) => s.len > 0 && /^M[\d.-]/.test(s.d))).toBe(true)
  })
})
