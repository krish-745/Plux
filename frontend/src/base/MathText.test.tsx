// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import MathText from './MathText'

const html = (t: string) => renderToStaticMarkup(<MathText text={t} />)

describe('MathText', () => {
  it('draws bank maths with KaTeX', () => {
    expect(html('What is $1/\\sqrt{LC}$?')).toContain('class="katex"')
    expect(html('$$x^2$$')).toContain('math-block')
  })
  it('leaves money and plain text alone', () => {
    expect(html('A (5 kg, $30), B (20 kg, $100)')).not.toContain('katex')
    expect(html('plain')).toBe('<span>plain</span>')
  })
  it('bold, and bad TeX stays as written', () => {
    expect(html('**hi**')).toContain('<strong>hi</strong>')
    expect(html('$\\badcmd{$')).not.toContain('katex')
  })
})
