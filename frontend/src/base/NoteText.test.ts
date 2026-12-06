import { describe, expect, it } from 'vitest'
import { parseNote } from './NoteText'

describe('parseNote', () => {
  it('draws headings, lists and display maths, and leaves out image links and repeated captions', () => {
    const md = [
      '### Exergy analysis of a Vapor power cycle...',
      '',
      '![Network diagram: a graph](abc_img.jpg)',
      '',
      '- Relax all edges  $V-1$  times.',
      '- Check for negative-weight cycles.',
      '',
      '$$A_{f1} = m_g c_{pg}',
      '[T_i - T_o]$$',
      '',
      '> **Figure:** A T-s diagram.',
      '>',
      '> Scientific illustration: T-s diagram again.',
    ].join('\n')
    const n = parseNote(md)
    expect(n.map((x) => x.t)).toEqual(['h', 'ul', 'math', 'fig'])
    expect(n[0]).toEqual({ t: 'h', text: 'Exergy analysis of a Vapor power cycle' })
    expect(n[1]).toEqual({ t: 'ul', items: ['Relax all edges  $V-1$  times.', 'Check for negative-weight cycles.'] })
    expect(n[2]).toEqual({ t: 'math', tex: 'A_{f1} = m_g c_{pg}\n[T_i - T_o]' })
    expect(n[3]).toEqual({ t: 'fig', lines: ['**Figure:** A T-s diagram.'] })
  })

  it('keeps a PDF passage word for word: numbered questions as a list, their wrapped lines joined to them', () => {
    const pdf = 'Tutorial Sheet #3\n1. Classify the following random variables:\nX: accidents per year.\n2. Find and plot the CDFs'
    const n = parseNote(pdf)
    expect(n[0]).toEqual({ t: 'p', lines: ['Tutorial Sheet #3'] })
    expect(n[1]).toEqual({ t: 'ol', items: ['Classify the following random variables:\nX: accidents per year.', 'Find and plot the CDFs'] })
  })

  it('leaves an unclosed $$ as written', () => {
    expect(parseNote('$$x + 1')).toEqual([{ t: 'p', lines: ['$$x + 1'] }])
  })
})

describe('runLines and image links', () => {
  it('joins an inline formula that wraps onto the next line', async () => {
    const { runLines } = await import('./NoteText')
    expect(runLines('(i) $P(A|B) \\geq\nP(A)$ holds\nnext line')).toEqual(['(i) $P(A|B) \\geq P(A)$ holds', 'next line'])
  })
  it('drops an image link in the middle of a line', () => {
    expect(parseNote('D 2 E ![a graph](x_img.jpg) and on')).toEqual([{ t: 'p', lines: ['D 2 E  and on'] }])
  })
})
