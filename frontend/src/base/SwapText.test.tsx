// @vitest-environment happy-dom
/* SwapText must never strand its label hidden, however fast the text changes. */
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SwapText from './SwapText'

beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const span = (c: HTMLElement) => c.querySelector('.t-text-swap') as HTMLSpanElement

describe('SwapText', () => {
  it('swaps to the new text and ends visible', () => {
    const { container, rerender } = render(<SwapText text="Start · 10 min" />)
    rerender(<SwapText text="Start · 5 min" />)
    act(() => vi.advanceTimersByTime(400))
    expect(span(container).textContent).toBe('Start · 5 min')
    expect(span(container).className).toBe('t-text-swap')
  })

  it('ends visible when the text changes and comes back inside one swap (A, B, A)', () => {
    const { container, rerender } = render(<SwapText text="Start · 10 min" />)
    rerender(<SwapText text="Start · 5 min" />)
    rerender(<SwapText text="Start · 30 min" />)
    rerender(<SwapText text="Start · 10 min" />)
    act(() => vi.advanceTimersByTime(400))
    expect(span(container).textContent).toBe('Start · 10 min')
    expect(span(container).className).toBe('t-text-swap')
  })
})
