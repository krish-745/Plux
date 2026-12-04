// @vitest-environment happy-dom
/* Changing place: which URLs are places, which clicks change place in place, and which places count as seen. */
import { describe, expect, it } from 'vitest'
import { placeHref, placeOf } from './places'
import { notePlace, placeClick, placeSeen } from './placeNav'

const at = (path: string) => new URL(path, 'http://localhost:5190')

describe('places', () => {
  it('knows a place by its riff or by /mvp’s hash, and nothing else', () => {
    expect(placeOf(at('/riffs/plan/v1?sheet=history'))).toBe('map')
    expect(placeOf(at('/riffs/today/v2'))).toBe('today')
    expect(placeOf(at('/mvp#board/bst'))).toBe('board')
    expect(placeOf(at('/mvp#lessons/bst'))).toBe('board')
    expect(placeOf(at('/mvp#arena'))).toBe('arena')
    expect(placeOf(at('/mvp#studio/plan'))).toBeNull()
    expect(placeOf(at('/riffs/onboarding/v4'))).toBeNull()
    expect(placeOf(at('/#today'))).toBeNull()
  })
  it('sends a place with a riff to its latest riff, and the Board to /mvp', () => {
    expect(placeHref('today')).toMatch(/^\/riffs\/today\/v\d+$/)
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
    history.replaceState(null, '', '/riffs/today/v2')
    expect(click('/riffs/plan/v1')).toMatch(/\/riffs\/plan\/v1$/)
    expect(click('/mvp#board')).toMatch(/\/mvp#board$/)
  })
  it('leaves new-tab clicks, other routes and rooms inside a place to the browser', () => {
    history.replaceState(null, '', '/riffs/today/v2')
    expect(click('/riffs/plan/v1', { metaKey: true })).toBeNull()
    expect(click('/riffs/onboarding/v4')).toBeNull()
    history.replaceState(null, '', '/mvp#arena')
    expect(click('/mvp#arena/mock')).toBeNull()
    history.replaceState(null, '', '/')
    expect(click('/riffs/plan/v1')).toBeNull() // the frozen prototype keeps its plain links
  })
})

describe('seen places', () => {
  it('counts a place as seen once the student has left it, so coming back is plain', () => {
    notePlace(at('/riffs/notebook/v1'))
    expect(placeSeen('notebook')).toBe(false)
    notePlace(at('/riffs/you/v1'))
    expect(placeSeen('notebook')).toBe(true)
    expect(placeSeen('you')).toBe(false)
  })
})
