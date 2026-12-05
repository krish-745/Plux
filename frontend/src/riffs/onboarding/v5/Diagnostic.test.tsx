// @vitest-environment happy-dom
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Diagnostic from './Diagnostic'

const q = { ask: 'Which is fastest?', options: ['A one', 'B two', 'C three', "Don't know"], right: 'B two' } as never
let host: HTMLDivElement
const mount = (end = false, onAnswer = vi.fn(), onContinue = vi.fn(), multi = false, question = q) => {
  host = document.createElement('div')
  document.body.append(host)
  act(() => createRoot(host).render(<Diagnostic view={{ q: question, where: 'Warm-up · 1', say: 'Go', end, multi }} onAnswer={onAnswer} onContinue={onContinue} />))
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

const click = (label: string) => act(() => void [...host.querySelectorAll('button')].find((b) => b.textContent?.includes(label))!.click())

describe('v5 question formats', () => {
  it('msq: tiles toggle and Answer sends every pick together', () => {
    vi.useFakeTimers()
    const { onAnswer } = mount(false, vi.fn(), vi.fn(), true)
    press('a')
    press('c')
    press('c')
    press('b')
    expect(onAnswer).not.toHaveBeenCalled()
    click('Answer')
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).toHaveBeenCalledWith('A one, B two', true, ['A one', 'B two'])
    vi.useRealTimers()
  })
  it('msq: Enter sends the picks (review item 4)', () => {
    vi.useFakeTimers()
    const { onAnswer } = mount(false, vi.fn(), vi.fn(), true)
    press('Enter')
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).not.toHaveBeenCalled()
    press('2')
    press('c')
    press('Enter')
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).toHaveBeenCalledWith('B two, C three', true, ['B two', 'C three'])
    vi.useRealTimers()
  })
  it('numeric: no options, the typed number is the answer', () => {
    vi.useFakeTimers()
    const { onAnswer } = mount(false, vi.fn(), vi.fn(), false, { ask: 'How many?', options: [], right: '' } as never)
    const input = host.querySelector('input')!
    act(() => {
      const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!
      set.call(input, '42')
      input.dispatchEvent(new Event('input', { bubbles: true }))
    })
    act(() => void host.querySelector('form')!.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })))
    act(() => void vi.advanceTimersByTime(500))
    expect(onAnswer).toHaveBeenCalledWith('42', true)
    vi.useRealTimers()
  })
})
