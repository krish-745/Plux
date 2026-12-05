/* The scroll and wait rules (wait.ts), after Chloé Maillot's "Designing the scroll" and "Designing the wait". */
import { describe, expect, it } from 'vitest'
import { STREAM_MS, STREAM_WORDS } from './runtime'
import { BOTTOM_BAND, CADENCE_MAX, CADENCE_MIN, ELAPSED_AFTER, LOADER_AFTER, STREAM_CADENCE, arrivedWords, cadenceFor, elapsedWords, keyGesture, shouldReattach, waitStage } from './wait'

describe('the wait', () => {
  it('shows nothing under 400 ms, the dots until 4 s, then the time and the step', () => {
    expect(LOADER_AFTER).toBe(400)
    expect(ELAPSED_AFTER).toBe(4000)
    expect(waitStage(0)).toBe('none')
    expect(waitStage(399)).toBe('none')
    expect(waitStage(400)).toBe('loader')
    expect(waitStage(3999)).toBe('loader')
    expect(waitStage(4000)).toBe('elapsed')
  })
  it('says elapsed time in whole seconds, then minutes', () => {
    expect(elapsedWords(4000)).toBe('4 s')
    expect(elapsedWords(59_999)).toBe('59 s')
    expect(elapsedWords(65_400)).toBe('1 min 5 s')
    expect(elapsedWords(-5)).toBe('0 s')
  })
})

describe('the stream', () => {
  it('runs a word at a time at 60 ms, about four times reading speed', () => {
    expect(STREAM_CADENCE).toBe(60)
    expect(STREAM_MS).toBe(60)
    expect(STREAM_WORDS).toBe(1)
  })
  it('adapts to how fast words arrive, clamped to 40–120 ms a word', () => {
    expect(cadenceFor()).toBe(60)
    expect(cadenceFor(Number.NaN)).toBe(60)
    expect(cadenceFor(10)).toBe(CADENCE_MIN)
    expect(cadenceFor(85)).toBe(85)
    expect(cadenceFor(400)).toBe(CADENCE_MAX)
  })
})

describe('the scroll', () => {
  it('comes back only to a reader scrolling down into the last line', () => {
    expect(BOTTOM_BAND).toBe(22)
    expect(shouldReattach(10, 'down')).toBe(true)
    expect(shouldReattach(22, 'down')).toBe(true)
    expect(shouldReattach(23, 'down')).toBe(false)
    expect(shouldReattach(4, 'up')).toBe(false)
    expect(shouldReattach(4, null)).toBe(false)
  })
  it('reads a key as up, down or no scroll', () => {
    expect(keyGesture('ArrowUp')).toBe('up')
    expect(keyGesture('PageUp')).toBe('up')
    expect(keyGesture(' ', true)).toBe('up')
    expect(keyGesture(' ')).toBe('down')
    expect(keyGesture('End')).toBe('down')
    expect(keyGesture('a')).toBeNull()
  })
  it('the jump pill says what arrived, and nothing when nothing did', () => {
    const left = { count: 4, last: 120 }
    expect(arrivedWords(left, { count: 4, last: 120, writing: false })).toBeNull()
    expect(arrivedWords(left, { count: 4, last: 180, writing: true })).toBe('Plux is still writing')
    expect(arrivedWords(left, { count: 4, last: 180, writing: false })).toBe('More from Plux')
    expect(arrivedWords(left, { count: 5, last: 10, writing: true })).toBe('Plux is replying')
    expect(arrivedWords(left, { count: 5, last: 10, writing: false })).toBe('New message')
    expect(arrivedWords(left, { count: 7, last: 10, writing: false })).toBe('3 new messages')
  })
})
