// @vitest-environment happy-dom
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Transition } from './Transition'

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const Screen = ({ id }: { id: string }) => <Transition name="page" mode="out-in"><main key={id}>{id}</main></Transition>

describe('Transition, out-in', () => {
  it('ends on the last screen asked for, even when screens turn back mid-way', () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'requestAnimationFrame', 'cancelAnimationFrame'] })
    const { rerender, container } = render(<Screen id="admin" />)
    const step = (ms: number) => act(() => void vi.advanceTimersByTime(ms))
    // admin → today → admin → today, each before the last leave has finished.
    rerender(<Screen id="today" />)
    step(5)
    rerender(<Screen id="admin" />)
    step(5)
    rerender(<Screen id="today" />)
    for (let i = 0; i < 20; i++) step(50)
    expect(container.textContent).toBe('today')
  })
})
