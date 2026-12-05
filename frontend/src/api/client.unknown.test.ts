import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { forgetUnknownStudent, ONBOARDING_HREF } from './client'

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
    store.set('funda.sid', 'U0003')
    const l = loc('/riffs/plan/v1')
    expect(forgetUnknownStudent(body('U0003'), l)).toBe(true)
    expect(store.has('funda.sid')).toBe(false)
    expect(l.assign).toHaveBeenCalledWith(ONBOARDING_HREF)
  })

  it('uses the ?sid= in the URL as the current student', () => {
    const l = loc('/riffs/today/v2', '?sid=U0009')
    expect(forgetUnknownStudent(body('U0009'), l)).toBe(true)
    expect(l.assign).toHaveBeenCalledOnce()
  })

  it('leaves other 404s, other students and the pages that pick students alone', () => {
    store.set('funda.sid', 'U0003')
    expect(forgetUnknownStudent(JSON.stringify({ detail: 'Not Found' }), loc('/riffs/plan/v1'))).toBe(false)
    expect(forgetUnknownStudent(body('S028'), loc('/riffs/plan/v1'))).toBe(false)
    expect(forgetUnknownStudent(body('U0003'), loc('/riffs/onboarding/v4'))).toBe(false)
    expect(forgetUnknownStudent(body('U0003'), loc('/mvp', '', '#admin'))).toBe(false)
    expect(store.get('funda.sid')).toBe('U0003')
  })
})
