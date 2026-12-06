import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { DEMO_STUDENTS, isStudentPage, setDemoLocked } from './demoStudents'
import { DEFAULT_SID, chosenSid, sid } from './client'
import { blockedHere } from './DemoGate'

const store = new Map<string, string>()
const at = (search = '') => vi.stubGlobal('window', { location: { search } })

describe('the demo lock (decision 4)', () => {
  beforeEach(() => {
    store.clear()
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k)
    })
  })
  afterEach(() => { vi.unstubAllGlobals(); setDemoLocked(false) })

  it('is off by default: any student, the dev default when none', () => {
    at('?sid=C001')
    expect(sid()).toBe('C001')
    at()
    store.clear()
    expect(sid()).toBe(DEFAULT_SID)
    expect(chosenSid()).toBe(null)
  })

  it('locked: no student opens the first demo student, never a sample persona', () => {
    setDemoLocked(true)
    at()
    expect(sid()).toBe(DEMO_STUDENTS[0])
    expect(chosenSid()).toBe(DEMO_STUDENTS[0])
  })

  it('locked: a demo ?sid= is remembered, any other is not', () => {
    setDemoLocked(true)
    at('?sid=C011')
    expect(sid()).toBe('C011')
    at('?sid=C001')
    expect(sid()).toBe('C001')
    expect(store.get('funda.sid')).toBe('C011')
  })

  it('blocks only student places, and only for a student outside the three', () => {
    setDemoLocked(true)
    expect(blockedHere('/riffs/today/v3', '', 'C001')).toBe(true)
    expect(blockedHere('/mvp', '#board', 'C001')).toBe(true)
    expect(blockedHere('/riffs/today/v3', '', 'S037')).toBe(false)
    expect(blockedHere('/mvp', '#admin/turns', 'C001')).toBe(false)
    expect(blockedHere('/riffs/onboarding/v4', '', 'U0001')).toBe(false)
    expect(isStudentPage('/lab', '')).toBe(false)
    setDemoLocked(false)
    expect(blockedHere('/riffs/today/v3', '', 'C001')).toBe(false)
  })
})
