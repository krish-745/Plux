// @vitest-environment happy-dom
/* Plux's reply as light markdown: structure shows, maths draws, money stays money, raw HTML and images never render. */
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import ReplyMarkdown, { closeOpen, hasMarkdown, protectMaths } from './Markdown'

afterEach(cleanup)

const draw = (text: string, live = false) => render(<ReplyMarkdown text={text} live={live} />).container

describe('ReplyMarkdown', () => {
  it('draws paragraphs, lists, bold, italics and code', () => {
    const c = draw('First do this:\n\n- **one**\n- *two*\n\n1. `x = 1`\n2. run it\n\nDone.')
    expect(c.querySelectorAll('ul li')).toHaveLength(2)
    expect(c.querySelectorAll('ol li')).toHaveLength(2)
    expect(c.querySelector('strong')?.textContent).toBe('one')
    expect(c.querySelector('em')?.textContent).toBe('two')
    expect(c.querySelector('code')?.textContent).toBe('x = 1')
    expect(c.querySelectorAll('p').length).toBeGreaterThanOrEqual(2)
    expect(c.textContent).not.toContain('**')
  })

  it('draws maths with KaTeX and leaves money alone', () => {
    const c = draw('The cost is $30 and $40. Solve $x^2 = 4$ then $$a_1 * b_2$$')
    expect(c.querySelectorAll('.katex')).toHaveLength(2)
    expect(c.querySelector('.math-block .katex')).not.toBeNull()
    expect(c.textContent).toContain('$30 and $40')
  })

  it('keeps dollars inside code as code', () => {
    const { md, maths } = protectMaths('Run `echo $HOME$` and $y$')
    expect(maths).toHaveLength(1)
    expect(md).toContain('`echo $HOME$`')
  })

  it('never renders raw HTML or images', () => {
    const c = draw('Hi <script>alert(1)</script> <b>x</b>\n\n![a](https://example.com/a.png)')
    expect(c.querySelector('script')).toBeNull()
    expect(c.querySelector('b')).toBeNull()
    expect(c.querySelector('img')).toBeNull()
  })

  it('a heading reads as a bold line, a link opens in a new tab', () => {
    const c = draw('## Steps\n\nSee [notes](https://example.com).')
    expect(c.querySelector('h2')).toBeNull()
    expect(c.querySelector('.cht-md-h')?.textContent).toBe('Steps')
    expect(c.querySelector('a')?.getAttribute('target')).toBe('_blank')
  })

  it('while streaming, a half-written bold or code span shows no raw symbols', () => {
    expect(closeOpen('this is **bol')).toBe('this is **bol**')
    expect(closeOpen('then **')).toBe('then ')
    expect(closeOpen('use `x')).toBe('use `x`')
    expect(closeOpen('```py\nx = 1')).toBe('```py\nx = 1\n```')
    expect(draw('this is **bol', true).textContent).not.toContain('*')
  })

  it('plain one-liners skip markdown so they keep the word stream', () => {
    expect(hasMarkdown('Redo convolution first.')).toBe(false)
    expect(hasMarkdown('- a\n- b')).toBe(true)
    expect(hasMarkdown('Solve $x$')).toBe(true)
  })
})
