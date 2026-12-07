import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { forgetUnknownStudent, ONBOARDING_HREF, startsWithoutStudent } from './client'

const store = new Map<string, string>()
const loc = (pathname: string, search = '', hash = '') => ({ pathname, search, hash, assign: vi.fn() })
const body = (id: string) => JSON.stringify({ detail: `unknown student ${id}` })

describe('forgetUnknownStudent', () => {
  beforeEach(() => {
    store.clear()
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k)
    })
  })
  afterEach(() => vi.unstubAllGlobals())

  it('forgets the remembered student and starts onboarding when the backend no longer knows them', () => {
    store.set('plux.sid', 'U0003')
    const l = loc('/plan')
    expect(forgetUnknownStudent(body('U0003'), l)).toBe(true)
    expect(store.has('plux.sid')).toBe(false)
    expect(l.assign).toHaveBeenCalledWith(ONBOARDING_HREF)
  })

  it('uses the ?sid= in the URL as the current student', () => {
    const l = loc('/today', '?sid=U0009')
    expect(forgetUnknownStudent(body('U0009'), l)).toBe(true)
    expect(l.assign).toHaveBeenCalledOnce()
  })

  it('leaves other 404s, other students and the pages that pick students alone', () => {
    store.set('plux.sid', 'U0003')
    expect(forgetUnknownStudent(JSON.stringify({ detail: 'Not Found' }), loc('/plan'))).toBe(false)
    expect(forgetUnknownStudent(body('S028'), loc('/plan'))).toBe(false)
    expect(forgetUnknownStudent(body('U0003'), loc('/onboarding'))).toBe(false)
    expect(forgetUnknownStudent(body('U0003'), loc('/mvp', '', '#admin'))).toBe(false)
    expect(store.get('plux.sid')).toBe('U0003')
  })
})

describe('startsWithoutStudent', () => {
  const at = (pathname: string, hash = '') => ({ pathname, hash })
  it('sends a student page with nobody chosen to onboarding', () => {
    expect(startsWithoutStudent(at('/today'), null)).toBe(true)
  })
  it('leaves a chosen student, onboarding, admin and non-student pages alone', () => {
    expect(startsWithoutStudent(at('/today'), 'U0001')).toBe(false)
    expect(startsWithoutStudent(at('/onboarding'), null)).toBe(false)
    expect(startsWithoutStudent(at('/plan', '#admin'), null)).toBe(false)
    expect(startsWithoutStudent(at('/lab'), null)).toBe(false)
  })
})
