import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, LiveError, featureOff, liveOr, missed, offAs, setStrictLive } from './client'

/* The deck route answers 403 {"detail":{"reason":"disabled"}} while P1_DAILY_CHALLENGE is off. Today must still load. */
const off = () => new ApiError(403, '/api/students/U0001/deck', '{"detail":{"reason":"disabled","feature":"daily_challenge"}}')

describe('a switched-off feature', () => {
  afterEach(() => { setStrictLive(false); missed.clear(); vi.restoreAllMocks() })

  it('is told apart from other errors', () => {
    expect(featureOff(off())).toBe(true)
    expect(featureOff(new ApiError(403, '/x', '{"detail":"forbidden"}'))).toBe(false)
    expect(featureOff(new ApiError(500, '/x', '{"detail":{"reason":"disabled"}}'))).toBe(false)
    expect(featureOff(new Error('down'))).toBe(false)
  })

  it('is a live answer in strict mode, not a failed load', async () => {
    setStrictLive(true)
    const r = await liveOr<{ status?: string }>(() => offAs(() => Promise.reject(off()), { status: 'disabled' }), {}, 'deck')
    expect(r).toEqual({ data: { status: 'disabled' }, live: true })
    expect(missed.get()).toEqual([])
  })

  it('still fails the load for any other error in strict mode', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    setStrictLive(true)
    await expect(liveOr(() => offAs(() => Promise.reject(new Error('down')), {}), {}, 'deck')).rejects.toBeInstanceOf(LiveError)
    expect(missed.get()).toEqual(['deck'])
  })
})
