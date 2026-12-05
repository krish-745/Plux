// @vitest-environment happy-dom
/* You v1's server saves (api-prefs.ts, sections/Keeps.tsx): live, a setting, a dispute and the habit reset change the
   screen only after a 2xx, and a refusal leaves it as it was with a line saying so. A "would replace" proposal never
   sends "Don't keep" and waits behind the ones that can be declined. */
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const calls: { path: string; method?: string; json?: unknown }[] = []
let fail: number | null = null
vi.mock('@/api/client', async (orig) => {
  const real = await orig<typeof import('@/api/client')>()
  const api = vi.fn(async (path: string, init?: { method?: string; json?: unknown }) => {
    calls.push({ path, method: init?.method, json: init?.json })
    if (fail != null) throw new real.ApiError(fail, path, '{"detail":"no"}')
    return { ok: true }
  })
  return { ...real, sid: () => 'SX01', api, get: (p: string) => api(p), post: (p: string, json?: unknown) => api(p, { method: 'POST', json }) }
})

import { BELIEFS, type Belief } from './data'
import { disputeK, errorAt, prefs, resetHabitsK, savePref, setReachable, undisputeK } from './api-prefs'
import { declineK, forgetK } from './api'
import { more } from './api-more'
import { record, reset } from './record'
import { live } from './state'
import Keeps from './sections/Keeps'
import Record from './sections/Record'
import { fireEvent } from '@testing-library/react'

vi.spyOn(console, 'warn').mockImplementation(() => {})
afterEach(cleanup)
beforeEach(() => {
  reset(); calls.length = 0; fail = null; prefs.error = null
  setReachable(true)
  more.habits.live = false; more.record.live = false
  live.beliefs = null; live.memIds = {}; live.replacing = {}
})

describe('settings', () => {
  it('applies a setting only after the server says yes', async () => {
    expect(await savePref('tone', 'Strict', () => (record.tone = 'Strict'))).toBe(true)
    expect(record.tone).toBe('Strict')
    expect(calls[0]).toEqual({ path: '/api/students/SX01/you/settings', method: 'PUT', json: { tone: 'Strict' } })
  })
  it('leaves the setting as it was on a refusal, and says so', async () => {
    const was = record.lang
    fail = 422
    expect(await savePref('lang', 'Hindi', () => (record.lang = 'Hindi'))).toBe(false)
    expect(record.lang).toBe(was)
    expect(errorAt('settings')).toMatch(/Couldn’t save the language/)
    expect(errorAt('beliefs')).toBeNull()
  })
  it('with no backend, changes locally and sends nothing', async () => {
    setReachable(false)
    await savePref('effort', 'Deep', () => (record.effort = 'Deep'))
    expect(record.effort).toBe('Deep')
    expect(calls).toHaveLength(0)
  })
})

describe('disputes', () => {
  const b = BELIEFS[0]!
  it('marks a live belief disputed only after the PUT lands', async () => {
    live.beliefs = [b as Belief]
    fail = 500
    expect(await disputeK(b.id)).toBe(false)
    expect(record.beliefs[b.id]!.disputed).toBeFalsy()
    expect(errorAt('beliefs')).toMatch(/dispute/)
    fail = null
    expect(await disputeK(b.id)).toBe(true)
    expect(record.beliefs[b.id]!.disputed?.yours).toBe('I know this')
    fail = 500
    expect(await undisputeK(b.id)).toBe(false)
    expect(record.beliefs[b.id]!.disputed).toBeTruthy()
  })
  it('never sends a sample belief', async () => {
    await disputeK(b.id)
    expect(calls).toHaveLength(0)
    expect(record.beliefs[b.id]!.disputed).toBeTruthy()
  })
})

describe('habit reset', () => {
  it('says Reset only after POST /habits/reset lands', async () => {
    more.habits.live = true
    fail = 503
    expect(await resetHabitsK()).toBe(false)
    expect(record.habitsReset).toBe(false)
    fail = null
    expect(await resetHabitsK()).toBe(true)
    expect(record.habitsReset).toBe(true)
    expect(calls.at(-1)?.path).toBe('/api/students/SX01/habits/reset')
  })
})

describe('a would-replace proposal', () => {
  it("sends nothing on Don't keep, hides the button and waits behind a plain one", async () => {
    const p1 = { id: 'm1', group: 'About you', fact: 'Moved to hostel B', from: 'Chat', day: 'today', status: 'proposed' } as const
    const p2 = { ...p1, id: 'm2', fact: 'Likes mornings' }
    record.kept = [{ ...p1 }, { ...p2 }]
    live.memIds = { m1: 1, m2: 2 }
    live.replacing = { m1: true }
    await declineK('m1')
    expect(calls.filter((c) => c.method === 'POST' || c.method === 'DELETE')).toHaveLength(0)
    render(<Keeps />)
    expect(screen.getByText('Likes mornings')).toBeTruthy()
    expect(screen.getByText('Don’t keep')).toBeTruthy()
    live.replacing = { m1: true, m2: true }
    cleanup(); render(<Keeps />)
    expect(screen.queryByText('Don’t keep')).toBeNull()
  })
})

describe('memory actions', () => {
  it('a refused forget gives no receipt and says so on Keeps', async () => {
    record.kept = [{ id: 'm9', group: 'About you', fact: 'Lives in hostel B', from: 'Chat', day: 'today', status: 'active' }]
    live.memIds = { m9: 9 }
    fail = 500
    await forgetK('m9')
    expect(record.receipt).toBeNull()
    expect(errorAt('keeps')).toMatch(/Couldn’t save the forget/)
  })
})

describe('CGPA', () => {
  it('live, a CGPA the server did not take is not shown, and the refusal is', async () => {
    more.record.live = true
    record.cgpaKnown = false
    render(<Record />)
    fireEvent.change(screen.getByLabelText('Your CGPA'), { target: { value: '7.7' } })
    fireEvent.submit(screen.getByLabelText('Your CGPA').closest('form')!)
    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(record.cgpaTyped).toBeNull()
  })
})
