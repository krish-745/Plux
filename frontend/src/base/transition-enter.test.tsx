// @vitest-environment happy-dom
/** On /mvp an entering element settles on its from-state before the transition is switched on (Transition.tsx › run). */
import { describe, expect, it } from 'vitest'
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { Transition } from './Transition'

;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true

/** Every class list the entering element passes through, in order. */
function enterTrail(edition: string) {
  document.documentElement.dataset.edition = edition
  const host = document.createElement('div')
  document.body.append(host)
  const root = createRoot(host)
  act(() => root.render(<Transition name="page"><div key="a">A</div></Transition>))
  const mo = new MutationObserver(() => {})
  mo.observe(host, { attributes: true, attributeOldValue: true, subtree: true, attributeFilter: ['class'] })
  act(() => root.render(<Transition name="page"><div key="b">B</div></Transition>))
  const b = [...host.querySelectorAll('div')].find((d) => d.textContent === 'B')
  const trail = mo.takeRecords().filter((r) => r.target === b).map((r) => r.oldValue ?? '')
  if (b) trail.push(b.className)
  mo.disconnect()
  act(() => root.unmount())
  host.remove()
  return trail
}

describe('Transition enter', () => {
  it('passes through the from class alone before active is added, on /mvp', () => {
    const trail = enterTrail('mvp')
    expect(trail).toContain('page-enter-from')
    expect(trail.at(-1)).toBe('page-enter-from page-enter-active')
  })
})
