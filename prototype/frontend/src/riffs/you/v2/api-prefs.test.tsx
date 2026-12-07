// @vitest-environment happy-dom
/* You v1's server saves (api-prefs.ts, sections/Keeps.tsx): live, a setting, a dispute and the habit reset change the
   screen only after a 2xx, and a refusal leaves it as it was with a line saying so. A "would replace" proposal never
   sends "Don't keep" and waits behind the ones that can be declined. */
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const calls: { path: string; method?: string; json?: unknown }[] = []
let fail: number | null = null
let failBody = '{"detail":"no"}'
let body: unknown = { ok: true }
vi.mock('@/api/client', async (orig) => {
  const real = await orig<typeof import('@/api/client')>()
  const api = vi.fn(async (path: string, init?: { method?: string; json?: unknown }) => {
    calls.push({ path, method: init?.method, json: init?.json })
    if (fail != null) throw new real.ApiError(fail, path, failBody)
    return body
  })
  return { ...real, sid: () => 'SX01', api, get: (p: string) => api(p), post: (p: string, json?: unknown) => api(p, { method: 'POST', json }) }
})

import { BELIEFS, type Belief } from './data'
import { disputeK, errorAt, prefs, resetHabitsK, savePref, setReachable, undisputeK } from './api-prefs'
import { declineK, editK, forgetK } from './api'
import { more, saveCgpa, seam } from './api-more'
import { buyNow, record, reset, setGrade, undoGrade } from './record'
import { live } from './state'
import Keeps from './sections/Keeps'
import Record from './sections/Record'
import Rewards from './sections/Rewards'
import { MARKS } from './data'
import { fireEvent } from '@testing-library/react'

vi.spyOn(console, 'warn').mockImplementation(() => {})
afterEach(cleanup)
beforeEach(() => {
  reset(); calls.length = 0; fail = null; failBody = '{"detail":"no"}'; body = { ok: true }; prefs.error = null
  seam.sendUnderTest = false; more.rewards.live = false; more.rewards.stamps = null; more.record.revision = {}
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
    expect(errorAt('settings')).toMatch(/Couldn’t change the language\. That wasn’t accepted/)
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
    expect(errorAt('memory')).toMatch(/Couldn’t forget that\./)
  })
})

describe('CGPA', () => {
  it('a blocked or planning answer (200 with error) is not a success; a plain 200 is', async () => {
    more.record.live = true
    seam.sendUnderTest = true
    body = { error: 'blocked', detail: 'needs a check first' }
    expect(await saveCgpa(7.7)).toBe(false)
    expect(calls.at(-1)).toMatchObject({ path: '/api/students/SX01/profile', method: 'POST', json: { cgpa: 7.7 } })
    body = { version: 2, changed: true }
    expect(await saveCgpa(7.7)).toBe(true)
  })
  it('sends nothing when the record is sample', async () => {
    seam.sendUnderTest = true
    expect(await saveCgpa(7.7)).toBe(false)
    expect(calls).toHaveLength(0)
  })
  it('live, the screen shows the CGPA only once saved, and the refusal otherwise', async () => {
    more.record.live = true
    seam.sendUnderTest = true
    record.cgpaKnown = false
    body = { error: 'blocked' }
    render(<Record />)
    fireEvent.change(screen.getByLabelText('Your CGPA'), { target: { value: '7.7' } })
    fireEvent.submit(screen.getByLabelText('Your CGPA').closest('form')!)
    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(record.cgpaTyped).toBeNull()
  })
})

describe('grades', () => {
  const live1 = () => { more.record.live = true; const r = record.rows.find((x) => x.grade)!; more.record.revision[r.id] = 1; return r }
  it('a refused grade change goes back and says so', async () => {
    const r = live1(); const was = r.grade
    fail = 409
    setGrade(r.id, was === 'AA' ? 'AB' : 'AA')
    await vi.waitFor(() => expect(errorAt('record')).toMatch(/Couldn’t change .*’s grade/))
    expect(record.rows.find((x) => x.id === r.id)!.grade).toBe(was)
  })
  it('live undo keeps the new grade until the server takes the old one back', async () => {
    const r = live1(); const was = r.grade; const to = was === 'AA' ? 'AB' : 'AA'
    body = { row: { revision: 2 }, replan: { status: 'unchanged', version: 1 } }
    setGrade(r.id, to)
    await vi.waitFor(() => expect(calls).toHaveLength(1))
    fail = 409
    undoGrade()
    await vi.waitFor(() => expect(errorAt('record')).toMatch(/Couldn’t undo/))
    expect(record.rows.find((x) => x.id === r.id)!.grade).toBe(to)
    fail = null
    undoGrade()
    await vi.waitFor(() => expect(record.rows.find((x) => x.id === r.id)!.grade).toBe(was))
    expect(record.replan).toBeNull()
  })
})

describe('shop', () => {
  it('live, spends nothing until the server says yes, and hands back its refusal', async () => {
    more.rewards.live = true
    const pts = record.points
    fail = 409; failBody = '{"detail":"One a week."}'
    expect(await buyNow('pack')).toBe('One a week. Nothing was spent.')
    expect(record.points).toBe(pts)
    expect(record.bought).not.toContain('pack')
    fail = null
    body = { stamps: {}, chalk: { total: 0, tier: 0, to_next: 0 }, wallet: pts - 10, streak: { streak: 0, kept_weeks: 0, this_week: { proof_days: 0, target: 4, kept: false } }, comeback: { count: 0 }, shop: [], bought: [{ item: 'pack', price: 10, day: 1 }] }
    expect(await buyNow('pack')).toBeNull()
    expect(record.points).toBe(pts - 10)
    expect(record.bought).toContain('pack')
  })
})

describe('marks', () => {
  it('lists and leaves out marks by the live count, not the sample one', () => {
    const [a, b] = MARKS.filter((m) => m.count) as [typeof MARKS[number], typeof MARKS[number]]
    more.rewards.stamps = { [a.t]: 0, [b.t]: 97 }
    render(<Rewards />)
    expect(screen.getByText(/Not yet:/).textContent).toContain(a.t)
    expect(screen.getByText('×97')).toBeTruthy()
    const book = screen.getByRole('list', { name: 'Your marks' })
    expect(book.textContent).not.toContain(a.line)
  })
})

describe('editing what Plux keeps', () => {
  it('a refused edit keeps the editor open with the typed words', async () => {
    record.kept = [{ id: 'm9', group: 'About you', fact: 'Lives in hostel B', from: 'Chat', day: 'today', status: 'active' }]
    live.memIds = { m9: 9 }
    fail = 500
    render(<Keeps />)
    fireEvent.click(screen.getByText('Edit'))
    fireEvent.change(screen.getByLabelText('Edit what Plux keeps'), { target: { value: 'Lives in hostel C' } })
    fireEvent.submit(screen.getByLabelText('Edit what Plux keeps').closest('form')!)
    expect(await screen.findByRole('alert')).toBeTruthy()
    expect((screen.getByLabelText('Edit what Plux keeps') as HTMLInputElement).value).toBe('Lives in hostel C')
    expect(await editK('m9', 'x')).toBe(false)
  })
})
