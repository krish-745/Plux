// @vitest-environment happy-dom
import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { RollingNumber } from './RollingNumber'
import { DUR, dealDelays } from './Deal'
import { EmptyState } from './EmptyState'

/** Reel positions on the 30-cell strip, read back from each strip's transform. */
const positions = (el: HTMLElement) =>
  [...el.querySelectorAll<HTMLElement>('.rn-strip')].map((s) => Math.round((-parseFloat(s.style.transform.replace('translateY(', '')) * 30) / 100))

describe('RollingNumber', () => {
  it('turns up and carries when the value grows: 39 to 40 rolls the 9 forward through to 0', () => {
    const { container, rerender } = render(<RollingNumber value={39} />)
    expect(positions(container)).toEqual([13, 19])
    rerender(<RollingNumber value={40} />)
    expect(positions(container)).toEqual([14, 20])
  })

  it('turns down when the value falls, as a timer does: 1:00 to 0:59', () => {
    const { container, rerender } = render(<RollingNumber value="1:00" />)
    rerender(<RollingNumber value="0:59" />)
    // 1 to 0 down one, 0 to 5 down five, 0 to 9 down one: every reel moved to a lower cell.
    expect(positions(container)).toEqual([10, 5, 9])
  })

  it('gives screen readers the whole value once', () => {
    const { getByRole } = render(<RollingNumber value="2,002" label="2002 points" />)
    expect(getByRole('img').getAttribute('aria-label')).toBe('2002 points')
  })
})

describe('Deal', () => {
  it('speeds up as it deals and lands inside half a second', () => {
    const d = dealDelays(6)
    const gaps = d.slice(1).map((t, i) => t - d[i]!)
    expect(d[0]).toBe(0)
    gaps.slice(1).forEach((g, i) => expect(g).toBeLessThan(gaps[i]!))
    const row = dealDelays(3)
    expect(row.at(-1)! + DUR).toBeLessThanOrEqual(500)
  })
})

describe('EmptyState', () => {
  it('has one title, one line and at most one action, and its drawing is hidden from readers', () => {
    const { container, getByText, getByRole } = render(
      <EmptyState scene="tray" title="Nothing saved yet" action={<button type="button">Open a lesson</button>}>
        Save a line and it files itself here.
      </EmptyState>
    )
    expect(getByText('Nothing saved yet')).toBeTruthy()
    expect(getByRole('button', { name: 'Open a lesson' })).toBeTruthy()
    expect(container.querySelector('svg')!.getAttribute('aria-hidden')).toBe('true')
  })

  it.each(['tray', 'deck', 'trail', 'list', 'search', 'lock', 'results', 'clear', 'offline'] as const)('draws the %s scene with its line and one action', (scene) => {
    const { container, getByText, getByRole } = render(
      <EmptyState scene={scene} title="Title" action={<button type="button">Do it</button>}>
        The line.
      </EmptyState>
    )
    expect(container.querySelector(`.es-${scene} svg`)).toBeTruthy()
    expect(getByText('The line.')).toBeTruthy()
    expect(getByRole('button', { name: 'Do it' })).toBeTruthy()
  })
})
