// @vitest-environment happy-dom
/* Answer choices: each answer is drawn as what it is, picks by tap or by 1–4, and a read-only set only shows. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AnswerChoices, { answerShape } from './AnswerChoices'

afterEach(cleanup)

describe('answer shapes', () => {
  it('reads a number, a fraction, a row of values and text', () => {
    expect(answerShape('24').kind).toBe('num')
    expect(answerShape('0.85').kind).toBe('num')
    expect(answerShape('3/20')).toEqual({ kind: 'frac', parts: ['3', '20'] })
    expect(answerShape('2, 5, 1, 8, 3, 9')).toEqual({ kind: 'cells', parts: ['2', '5', '1', '8', '3', '9'] })
    expect(answerShape('Shortest job first').kind).toBe('text')
    expect(answerShape('A, B').kind).toBe('text') // two items is a phrase, not a row
  })
})

describe('AnswerChoices', () => {
  const choices = [{ id: 'a', label: '6' }, { id: 'b', label: '24' }, { id: 'c', label: '3/20' }]
  it('picks by tap and by its key, but not while typing', () => {
    const pick = vi.fn()
    render(<><AnswerChoices choices={choices} onPick={pick} /><input aria-label="field" /></>)
    fireEvent.click(screen.getByRole('button', { name: '24' }))
    fireEvent.keyDown(window, { key: '3' })
    expect(pick.mock.calls.map((c) => c[0])).toEqual(['b', 'c'])
    fireEvent.keyDown(screen.getByLabelText('field'), { key: '1' })
    expect(pick).toHaveBeenCalledTimes(2)
  })
  it('shows someone else’s answer without buttons, the pick ringed', () => {
    render(<AnswerChoices choices={choices} picked="a" label="Plux’s answer" />)
    const g = screen.getByRole('group', { name: 'Plux’s answer' })
    expect(g.querySelectorAll('button')).toHaveLength(0)
    expect(g.querySelector('.picked')?.getAttribute('aria-label')).toBe('6, picked')
  })
})
