import { afterEach, describe, expect, it, vi } from 'vitest'
import { LiveError, liveOr, missed, setStrictLive } from './client'

describe('liveOr', () => {
  afterEach(() => { setStrictLive(false); missed.clear(); vi.restoreAllMocks() })

  it('gives the sample and records the miss when strict mode is off', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    const r = await liveOr(() => Promise.reject(new Error('down')), { x: 1 }, 'demo')
    expect(r).toEqual({ data: { x: 1 }, live: false })
    expect(missed.get()).toEqual(['demo'])
  })

  it('throws LiveError instead of returning the sample in strict mode, and still records the miss', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    setStrictLive(true)
    await expect(liveOr(() => Promise.reject(new Error('down')), { x: 1 }, 'demo')).rejects.toBeInstanceOf(LiveError)
    expect(missed.get()).toEqual(['demo'])
  })

  it('returns live data and clears an earlier miss in strict mode', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    setStrictLive(true)
    await liveOr(() => Promise.reject(new Error('down')), 0, 'demo').catch(() => {})
    const r = await liveOr(async () => 7, 0, 'demo')
    expect(r).toEqual({ data: 7, live: true })
    expect(missed.get()).toEqual([])
  })
})
