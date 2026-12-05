/**
 * Flow's write handling (saves.ts): what's shown, what's queued, what's sent again before finish. The fake backend
 * keeps finish's own rules (onboarding.py finish): every step, claims, and a done check, or 409.
 */
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from './api'
import { makeSaves } from './saves'

const hung = () => new ApiError(0, 'the server didn’t answer in 6 seconds')

/** A backend that remembers what reached it, and fails the calls `down` names (status 0) or `refuse` names (422). */
function backend() {
  const saved = new Map<string, unknown>()
  const state = { claims: false, checkDone: false, down: new Set<string>(), refuse: new Set<string>() }
  const gate = (key: string) => {
    if (state.down.has(key)) throw hung()
    if (state.refuse.has(key)) throw new ApiError(422, `bad ${key}`)
  }
  const calls = {
    step: vi.fn(async (_id: string, step: string, value: unknown) => {
      gate(step)
      saved.set(step, value)
      return { saved: step }
    }),
    claimsAuto: vi.fn(async () => {
      gate('claims/auto')
      state.claims = true
      return { saved: 'claims' }
    }),
    checkSkip: vi.fn(async () => {
      gate('check/skip')
      state.checkDone = true
      return { done: true }
    }),
    checkNext: vi.fn(async () => {
      gate('check/next')
      return { done: false }
    })
  }
  const finish = async () => {
    gate('finish')
    const missing = ['who', 'background', 'time'].filter((s) => !saved.has(s))
    if (missing.length || !state.claims) throw new ApiError(409, `still to answer: ${[...missing, ...(state.claims ? [] : ['claims'])].join(', ')}`)
    if (!state.checkDone) throw new ApiError(409, 'finish the quick check first, or skip it')
    return { student_id: 'U1' }
  }
  return { calls, finish, saved, state }
}

describe('save: shown, and queued only when there was no answer', () => {
  it('a timed-out step is queued, shown, and sent again by flush', async () => {
    const b = backend()
    const toast = vi.fn()
    const s = makeSaves(b.calls, toast)
    b.state.down.add('who')
    expect(await s.save('d', 'who', { name: 'Asha' })).toEqual({ error: 'the server didn’t answer in 6 seconds' })
    expect(toast).toHaveBeenCalledWith('Couldn’t save who: the server didn’t answer in 6 seconds')
    expect([...s.queue.keys()]).toEqual(['who'])
    b.state.down.clear()
    await s.flush()
    expect(b.saved.get('who')).toEqual({ name: 'Asha' })
    expect(s.queue.size).toBe(0)
  })

  it('a refusal (422) is shown and NOT queued: a later good background save isn’t undone at finish', async () => {
    const b = backend()
    const toast = vi.fn()
    const s = makeSaves(b.calls, toast)
    await s.save('d', 'background', { programme: 'CSE', semester: 3 })
    b.state.refuse.add('background')
    await s.save('d', 'background', { programme: 'CSE', semester: 3, grades: { X: 11 } })
    expect(toast).toHaveBeenCalledWith('Couldn’t save background: bad background')
    expect(s.queue.size).toBe(0)
    await expect(s.flush()).resolves.toBeUndefined()
    expect(b.saved.get('background')).toEqual({ programme: 'CSE', semester: 3 })
  })

  it('a later good save of the same step takes it off the queue', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down.add('time')
    await s.save('d', 'time', { hours_per_week: 4 })
    b.state.down.clear()
    await s.save('d', 'time', { hours_per_week: 6 })
    expect(s.queue.size).toBe(0)
  })
})

describe('flush, before finish', () => {
  it('resends in the order things first failed: steps, then claims, then the check skip', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down = new Set(['background', 'claims/auto', 'check/skip'])
    await s.save('d', 'background', { semester: 3 })
    await s.claims('d')
    await s.skipCheck('d')
    expect([...s.queue.keys()]).toEqual(['background', 'claims/auto', 'check/skip'])
    b.state.down.clear()
    const order: string[] = []
    b.calls.step.mockImplementation(async (_i, step) => (order.push(step), { saved: step }))
    b.calls.claimsAuto.mockImplementation(async () => (order.push('claims'), { saved: 'claims' }))
    b.calls.checkSkip.mockImplementation(async () => (order.push('skip'), { done: true }))
    await s.flush()
    expect(order).toEqual(['background', 'claims', 'skip'])
  })

  it('a resend the backend now refuses is dropped, shown, and finish goes on', async () => {
    const b = backend()
    const toast = vi.fn()
    const s = makeSaves(b.calls, toast)
    b.state.down.add('voice')
    await s.save('d', 'voice', { voice: 'x' })
    b.state.down.clear()
    b.state.refuse.add('voice')
    await expect(s.flush()).resolves.toBeUndefined()
    expect(s.queue.size).toBe(0)
    expect(toast).toHaveBeenLastCalledWith('Couldn’t save voice: bad voice')
  })

  it('still no answer: flush throws, so finish isn’t tried, and the queue is kept for a later try', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down.add('who')
    await s.save('d', 'who', { name: 'A' })
    await expect(s.flush()).rejects.toMatchObject({ status: 0 })
    expect([...s.queue.keys()]).toEqual(['who'])
  })
})

describe('soft', () => {
  it('shows the error and returns the fallback', async () => {
    const toast = vi.fn()
    const s = makeSaves(backend().calls, toast)
    expect(await s.soft('load the subjects', async () => { throw hung() }, { subjects: [] })).toEqual({ subjects: [] })
    expect(toast).toHaveBeenCalledWith('Couldn’t load the subjects: the server didn’t answer in 6 seconds')
  })
  it('passes a good result through without a toast', async () => {
    const toast = vi.fn()
    const s = makeSaves(backend().calls, toast)
    expect(await s.soft('x', async () => 7, 0)).toBe(7)
    expect(toast).not.toHaveBeenCalled()
  })
})

describe('the check’s next question fails (review item 1)', () => {
  it('ends the run and tells the backend to skip the check', async () => {
    const b = backend()
    const toast = vi.fn()
    const s = makeSaves(b.calls, toast)
    b.state.down.add('check/next')
    expect(await s.next('d', 'check', b.calls.checkNext)).toEqual({ done: true })
    expect(toast).toHaveBeenCalledWith('The check stopped: the server didn’t answer in 6 seconds')
    expect(b.calls.checkSkip).toHaveBeenCalledTimes(1)
    expect(b.state.checkDone).toBe(true)
  })
  it('when the skip can’t get through either, it’s queued for finish', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down = new Set(['check/next', 'check/skip'])
    await s.next('d', 'check', b.calls.checkNext)
    expect([...s.queue.keys()]).toEqual(['check/skip'])
  })
  it('the test-out isn’t needed to finish: no skip is sent', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down.add('check/next')
    await s.next('d', 'testout', b.calls.checkNext)
    expect(b.calls.checkSkip).not.toHaveBeenCalled()
  })
})

describe('finish after a bad patch (the review’s two blocking cases, end to end)', () => {
  async function upTo(s: ReturnType<typeof makeSaves>) {
    await s.save('d', 'who', { name: 'A' })
    await s.save('d', 'background', { semester: 3 })
    await s.claims('d')
  }

  it('item 1: check/next times out mid-check, the server comes back, finish succeeds', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    await upTo(s)
    b.state.down = new Set(['check/next', 'check/skip'])
    await s.next('d', 'check', b.calls.checkNext)
    await s.save('d', 'time', { hours_per_week: 6 })
    b.state.down.clear()
    await s.flush()
    await expect(b.finish()).resolves.toEqual({ student_id: 'U1' })
  })

  it('item 2: the "Later" skip times out, the server comes back, finish succeeds', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    await upTo(s)
    b.state.down.add('check/skip')
    await s.skipCheck('d')
    await s.save('d', 'time', { hours_per_week: 6 })
    b.state.down.clear()
    await s.flush()
    await expect(b.finish()).resolves.toEqual({ student_id: 'U1' })
  })

  it('without the resend, the same run is refused (what the review found)', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    await upTo(s)
    b.state.down.add('check/skip')
    await s.skipCheck('d')
    await s.save('d', 'time', { hours_per_week: 6 })
    b.state.down.clear()
    await expect(b.finish()).rejects.toMatchObject({ status: 409, message: 'finish the quick check first, or skip it' })
  })

  it('claims/auto timing out is queued too (finish needs claims)', async () => {
    const b = backend()
    const s = makeSaves(b.calls, vi.fn())
    b.state.down.add('claims/auto')
    await s.save('d', 'who', { name: 'A' })
    await s.save('d', 'background', { semester: 3 })
    await s.claims('d')
    await s.skipCheck('d')
    await s.save('d', 'time', { hours_per_week: 6 })
    b.state.down.clear()
    await s.flush()
    await expect(b.finish()).resolves.toEqual({ student_id: 'U1' })
  })
})
