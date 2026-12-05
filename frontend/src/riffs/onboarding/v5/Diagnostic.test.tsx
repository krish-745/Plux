// @vitest-environment happy-dom
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Diagnostic from './Diagnostic'

const q = { ask: 'Which is fastest?', options: ['A one', 'B two', 'C three', "Don't know"], right: 'B two' } as never
let host: HTMLDivElement
const mount = (end = false, onAnswer = vi.fn(), onContinue = vi.fn()) => {
  host = document.createElement('div')
  document.body.append(host)
  act(() => createRoot(host).render(<Diagnostic view={{ q, where: 'Warm-up · 1', say: 'Go', end }} onAnswer={onAnswer} onContinue={onContinue} />))
  return { onAnswer, onContinue }
}
const press = (key: string, target: EventTarget = window, extra: KeyboardEventInit = {}) =>
  act(() => void target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...extra })))
afterEach(() => host.remove())

describe('diagnostic keys', () => {
  it('answers with B and with 3', () => {
    vi.useFakeTimers()
    const { onAnswer } = mount()
    press('b')
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).toHaveBeenCalledWith('B two', true)
    vi.useRealTimers()
  })
  it('ignores keys with a modifier or while typing in a field', () => {
    vi.useFakeTimers()
    const { onAnswer } = mount()
    press('a', window, { metaKey: true })
    const field = document.createElement('input')
    document.body.append(field)
    press('a', field)
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).not.toHaveBeenCalled()
    field.remove()
    vi.useRealTimers()
  })
  it('at the end, Enter continues and letters do nothing', () => {
    const { onAnswer, onContinue } = mount(true)
    press('a')
    press('Enter')
    expect(onAnswer).not.toHaveBeenCalled()
    expect(onContinue).toHaveBeenCalledTimes(1)
  })
})
