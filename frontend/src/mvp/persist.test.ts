// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { log, resetAll } from './log'
import { forget, startPersist } from './persist'
import { prefs } from './prefs'

afterEach(() => {
  resetAll()
  forget()
  vi.useRealTimers()
})

describe('what the student entered survives a reload (gap 4)', () => {
  it('saves changes and loads them back', async () => {
    vi.useFakeTimers()
    const stop = startPersist()
    prefs.voice = 'Strict'
    log.today = 9
    await vi.advanceTimersByTimeAsync(300)
    stop()
    prefs.voice = 'Warm'
    log.today = 0
    const again = startPersist()
    expect(prefs.voice).toBe('Strict')
    expect(log.today).toBe(9)
    again()
  })
  it('runs in memory when storage is blocked', () => {
    const spy = vi.spyOn(window.localStorage, 'getItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    const stop = startPersist()
    expect(prefs.voice).toBe('Warm')
    stop()
    spy.mockRestore()
  })
})
