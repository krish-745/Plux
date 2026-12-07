// @vitest-environment happy-dom
/* Changing place: which URLs are places, which clicks change place in place, and which places count as seen. */
import { describe, expect, it } from 'vitest'
import { placeHref, placeOf } from './places'
import { notePlace, placeClick, placeSeen } from './placeNav'

const at = (path: string) => new URL(path, 'http://localhost:5190')

describe('places', () => {
  it('knows a place by its riff or by /mvp’s hash, and nothing else', () => {
    expect(placeOf(at('/plan?sheet=history'))).toBe('map')
    expect(placeOf(at('/today'))).toBe('today')
    expect(placeOf(at('/mvp#board/bst'))).toBe('board')
    expect(placeOf(at('/mvp#lessons/bst'))).toBe('board')
    expect(placeOf(at('/mvp#arena'))).toBe('arena')
    expect(placeOf(at('/mvp#studio/plan'))).toBeNull()
    expect(placeOf(at('/onboarding'))).toBeNull()
    expect(placeOf(at('/#today'))).toBeNull()
  })
  it('sends a place with a riff to its latest riff, and the Board to /mvp', () => {
    expect(placeHref('today')).toBe('/today')
    expect(placeHref('board')).toBe('/mvp#board')
  })
})

describe('a click that changes place', () => {
  const click = (href: string, init: MouseEventInit = {}) => {
    const a = document.createElement('a')
    a.href = href
    document.body.append(a)
    const e = new MouseEvent('click', { bubbles: true, cancelable: true, button: 0, ...init })
    Object.defineProperty(e, 'target', { value: a })
    const out = placeClick(e)
    a.remove()
    return out
  }
  it('takes plain clicks from one place to another', () => {
    history.replaceState(null, '', '/today')
    expect(click('/plan')).toMatch(/\/plan$/)
    expect(click('/mvp#board')).toMatch(/\/mvp#board$/)
  })
  it('leaves new-tab clicks, other routes and rooms inside a place to the browser', () => {
    history.replaceState(null, '', '/today')
    expect(click('/plan', { metaKey: true })).toBeNull()
    expect(click('/onboarding')).toBeNull()
    history.replaceState(null, '', '/mvp#arena')
    expect(click('/mvp#arena/mock')).toBeNull()
    history.replaceState(null, '', '/')
    expect(click('/plan')).toBeNull() // the frozen prototype keeps its plain links
  })
})

describe('seen places', () => {
  it('counts a place as seen once the student has left it, so coming back is plain', () => {
    notePlace(at('/notebook'))
    expect(placeSeen('notebook')).toBe(false)
    notePlace(at('/you'))
    expect(placeSeen('notebook')).toBe(true)
    expect(placeSeen('you')).toBe(false)
  })
})
