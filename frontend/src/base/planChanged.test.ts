// @vitest-environment happy-dom
import { describe, expect, it, vi } from 'vitest'
import { emitPlanChanged, onPlanChanged } from './planChanged'

describe('planChanged', () => {
  it('reaches listeners on the raw event name until they unsubscribe', () => {
    const fn = vi.fn()
    const raw = vi.fn()
    window.addEventListener('funda:plan-changed', raw)
    const off = onPlanChanged(fn)
    emitPlanChanged({ from: 'today' })
    expect(fn).toHaveBeenCalledWith({ from: 'today' })
    expect(raw).toHaveBeenCalledOnce()
    off()
    emitPlanChanged()
    expect(fn).toHaveBeenCalledOnce()
    window.removeEventListener('funda:plan-changed', raw)
  })
})
