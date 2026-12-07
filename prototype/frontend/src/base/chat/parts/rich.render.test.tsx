// @vitest-environment happy-dom
/* A Plux reply keeps its shape: paragraphs, line breaks, "- " lists, **bold** and `code`, never one wall of words,
   and nothing in it is read as HTML. */
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { RichText, blocksOf, isRich } from './RichText'
import { StreamingText } from '../Chat'

afterEach(cleanup)

const lesson = 'Let’s do LP formulation.\n\nTemplate:\nLet x = quantity of product A\ny = quantity of product B\n\nConstraints:\n- A chair gives **₹30** profit\n- A table uses `4` hours\n\n1. Pick variables\n2. Write the objective'

describe('RichText', () => {
  it('splits a reply into paragraphs, line breaks and lists', () => {
    expect(blocksOf(lesson)).toEqual([
      { k: 'p', lines: ['Let’s do LP formulation.'] },
      { k: 'p', lines: ['Template:', 'Let x = quantity of product A', 'y = quantity of product B'] },
      { k: 'p', lines: ['Constraints:'] },
      { k: 'ul', items: ['A chair gives **₹30** profit', 'A table uses `4` hours'] },
      { k: 'ol', items: ['Pick variables', 'Write the objective'] }
    ])
  })

  it('puts back the breaks the live stream joined with a space', () => {
    expect(blocksOf('It makes chairs and tables. - A chair takes 2 hours. - A table takes 4 hours. Objective: Maximize Z')).toEqual([
      { k: 'p', lines: ['It makes chairs and tables.'] },
      { k: 'ul', items: ['A chair takes 2 hours.', 'A table takes 4 hours.'] },
      { k: 'p', lines: ['Objective: Maximize Z'] }
    ])
    expect(isRich('Plain words, one line. Nothing more.')).toBe(false)
  })

  it('draws lists, bold and code, and never raw HTML', () => {
    const { container } = render(<RichText text={`${lesson}\n<img src=x onerror=alert(1)>`} />)
    expect(container.querySelectorAll('p').length).toBe(4)
    expect(container.querySelectorAll('br').length).toBe(2)
    expect(container.querySelectorAll('ul li').length).toBe(2)
    expect(container.querySelectorAll('ol li').length).toBe(2)
    expect(container.querySelector('strong')?.textContent).toBe('₹30')
    expect(container.querySelector('code')?.textContent).toBe('4')
    expect(container.querySelector('img')).toBeNull()
    expect(container.textContent).toContain('<img src=x')
  })

  it('StreamingText hands a structured reply to RichText and keeps a plain line as words', () => {
    const { container, rerender } = render(<StreamingText text={lesson} />)
    expect(container.querySelector('.cht-rich ul')).toBeTruthy()
    rerender(<StreamingText text="One plain line." />)
    expect(container.querySelector('.cht-rich')).toBeNull()
    expect(container.querySelector('p.cht-said')).toBeTruthy()
  })
})
