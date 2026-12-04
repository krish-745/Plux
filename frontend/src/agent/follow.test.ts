import { beforeEach, describe, expect, it } from 'vitest'
import { agent, ask, clearAgent, closeAgent, retryTurn, stopTurn } from './agent'
import { atBottom, detaches, elapsedLabel, glide } from './follow'
import { dock } from '@/mvp/dock'

beforeEach(() => {
  clearAgent()
  closeAgent()
  dock.subject = null
})

describe('who owns the scroll', () => {
  it('only a human gesture upward detaches; our own scroll never does', () => {
    expect(detaches({ type: 'wheel', deltaY: -4 })).toBe(true)
    expect(detaches({ type: 'wheel', deltaY: 12 })).toBe(false)
    expect(detaches({ type: 'touchmove' })).toBe(true)
    expect(detaches({ type: 'scrollbar' })).toBe(true)
    for (const key of ['PageUp', 'ArrowUp', 'Home']) expect(detaches({ type: 'keydown', key })).toBe(true)
    expect(detaches({ type: 'keydown', key: ' ' })).toBe(false)
    expect(detaches({ type: 'keydown', key: ' ', shiftKey: true })).toBe(true)
    expect(detaches({ type: 'keydown', key: 'PageDown' })).toBe(false)
  })

  it('the bottom is a one-line band, fractional scrollTop included', () => {
    const m = { scrollHeight: 1000, clientHeight: 400 }
    expect(atBottom({ ...m, scrollTop: 599.5 }, 22)).toBe(true)
    expect(atBottom({ ...m, scrollTop: 580 }, 22)).toBe(true)
    expect(atBottom({ ...m, scrollTop: 570 }, 22)).toBe(false)
  })

  it('the glide re-aims at a moving end and lands exactly', () => {
    let pos = 0
    let end = 300
    for (let i = 0; i < 10; i++) pos = glide(pos, (end += 20))
    expect(pos).toBeGreaterThan(300)
    for (let i = 0; i < 60; i++) pos = glide(pos, end)
    expect(pos).toBe(end)
  })
})

describe('the wait', () => {
  it('names nothing under 4 s, then the elapsed seconds', () => {
    expect(elapsedLabel(3999)).toBe('')
    expect(elapsedLabel(4000)).toBe('4 s')
    expect(elapsedLabel(12_700)).toBe('12 s')
  })

  it('a turn records when it was sent', () => {
    const at = ask('what should I do next?')!
    expect(typeof at.started).toBe('number')
  })

  it('stop keeps the turn and what arrived, ends the work, and try again sends the same words', () => {
    const at = ask('what should I do next?')!
    stopTurn(at.id)
    expect(agent.turns).toHaveLength(1)
    expect(at.stopped).toBe(true)
    expect(at.seen).toBe(true)
    expect(agent.working).toBe(false)
    const again = retryTurn(at.id)!
    expect(again.q).toBe(at.q)
    expect(agent.turns).toHaveLength(2)
  })

  it('stop does nothing to a turn that already finished', () => {
    const at = ask('what should I do next?')!
    at.seen = true
    stopTurn(at.id)
    expect(at.stopped).toBeUndefined()
  })
})
