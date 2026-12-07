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

  it('a passage cut inside $$ ends with an ellipsis where the formula began', () => {
    expect(parseNote('Before.\n\n$$x + 1')).toEqual([{ t: 'p', lines: ['Before. …'] }])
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

describe('cut passages, tables, code and escaped dollars', () => {
  it('ends a passage cut inside a formula with an ellipsis, not raw TeX', async () => {
    const { cutTail } = await import('./NoteText')
    expect(cutTail('The sum outputs  $S_0, S_1$  shown. Then  $S_0, S_1, S')).toBe('The sum outputs  $S_0, S_1$  shown. Then …')
    expect(cutTail('a\n\n$$37 \\leq 43 \\quad l \\lefta')).toBe('a …')
    expect(cutTail('whole  $x$  text')).toBe('whole  $x$  text')
    expect(cutTail('MIPS: add \\$t0, \\$t1')).toBe('MIPS: add \\$t0, \\$t1')
  })
  it('reads a table without its rule, and leaves a mermaid block out', () => {
    const n = parseNote('| | 2 | 3 |\n|---|---|---|\n| $l_1[j]$ | 1 | 1 |\n\n```\ngraph LR; A --> B\n```\n\n```\nlw $t0, 4($s3)\n```')
    expect(n).toEqual([
      { t: 'table', rows: [['', '2', '3'], ['$l_1[j]$', '1', '1']] },
      { t: 'code', text: 'lw $t0, 4($s3)' },
    ])
  })
})

describe('figure captions with a fenced diagram, and odd image links', () => {
  it('keeps the caption, leaves out the fenced diagram inside it', () => {
    expect(parseNote('> **Figure:** A ripple adder.\n> ```mermaid\n> graph LR; A --> B\n> ```\n\nAfter.')).toEqual([
      { t: 'fig', lines: ['**Figure:** A ripple adder.'] },
      { t: 'p', lines: ['After.'] },
    ])
  })
  it('drops an image link whose alt holds brackets, and one cut before it closed', () => {
    expect(parseNote('A ![Circuit: gate [AND] x](f g.jpg) B\n\nC ![cut alt')).toEqual([{ t: 'p', lines: ['A  B'] }, { t: 'p', lines: ['C …'] }])
  })
})

describe('cutTail, more cut shapes', () => {
  it('cuts an image link that never closed, and does not count dollars in code', async () => {
    const { cutTail } = await import('./NoteText')
    expect(cutTail('source t;\n\nQues+\n\n![Network diagram: a graph.](b0b9bc30')).toBe('source t;\n\nQues+ …')
    expect(cutTail('Use `addi $s3, $s3, 4` here, and  $x \\neq')).toBe('Use `addi $s3, $s3, 4` here, and …')
  })
})

describe('labels', () => {
  it('reads a run of short lines as diagram labels, never a run of sentences', async () => {
    const { labels } = await import('./NoteText')
    expect(labels(['$q_{in}$', 'Boiler', '3', '2', 'Turbine'])).toBe(true)
    expect(labels(['Tutorial Sheet #3', 'X: accidents per year.', 'Y: time'])).toBe(false)
    expect(labels(['One.', 'Two.', 'Three.', 'Four.'])).toBe(false)
  })
})

describe('cutTail, bold', () => {
  it('cuts a bold run that never closed', async () => {
    const { cutTail } = await import('./NoteText')
    expect(cutTail('**Exergy:** yes\n\n**Net exergy input in t')).toBe('**Exergy:** yes …')
  })
})
