import { describe, expect, it } from 'vitest'
import { PLACES } from '../places'
import { MVP_TABS } from '../TabBar'
import { nextPlace, prevPlace, studying } from './PlacePeek'

describe('the next place under a page', () => {
  it('every place in the nav order has a tab, so a new place gets its card without touching the peek', () => {
    for (const id of PLACES) expect(MVP_TABS.some((t) => t.id === id), id).toBe(true)
  })
  it('follows the nav order and stops at the last place', () => {
    expect(nextPlace('today')?.id).toBe(PLACES[1])
    expect(nextPlace(PLACES[PLACES.length - 1]!)).toBeNull()
    expect(nextPlace('board')?.id).toBe('arena')
    expect(nextPlace(null)).toBeNull()
  })
  it('has the mirror for the pull-down: the place before, none before the first, none on the Board', () => {
    expect(prevPlace(PLACES[1]!)?.id).toBe(PLACES[0])
    expect(prevPlace(PLACES[0]!)).toBeNull()
    expect(prevPlace('board')?.id).toBe('map')
  })
})

describe('studying', () => {
  const at = (path: string) => new URL(path, 'http://localhost:5190')
  it('is a lesson on the Board or a room in the Arena, and nothing else', () => {
    expect(studying(at('/mvp#board/bst'))).toBe(true)
    expect(studying(at('/mvp#arena/mock'))).toBe(true)
    expect(studying(at('/mvp#board'))).toBe(false)
    expect(studying(at('/mvp#arena'))).toBe(false)
    expect(studying(at('/riffs/today/v2'))).toBe(false)
  })
})
