import { afterEach, describe, expect, it, vi } from 'vitest'
import { NO_STEP, approveProposal, declineProposal, goalNames, liveStep, markNudge, proposalText, type LiveToday } from './api'
import { act, liveAsks, stepOf, today, waitingCount, weekProof } from './state'

function reply(status: number, body: unknown) {
  const fn = vi.fn(async (_url: string, _init?: RequestInit) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } }))
  vi.stubGlobal('fetch', fn)
  return fn
}
afterEach(() => { vi.unstubAllGlobals(); today.live = null; act.scenario('normal') })

describe('the live step (C19)', () => {
  it('reads title, why and minutes from /today', () => {
    const st = liveStep({ step: { topic: 'T1', topic_name: 'Search trees', why: 'You started it.', reason_words: 'Finishes what you started', minutes: 25 } })
    expect(st).toMatchObject({ title: 'Search trees', why: 'You started it.', rule: 'Finishes what you started', min: 25 })
  })
  it('shows a live null step as "no step today", not the sample', () => {
    const st = liveStep({ step: null, exam_week: true })
    expect(st?.id).toBe(NO_STEP)
    expect(st?.why).toMatch(/exam window/)
  })
  it('keeps the sample when /today did not answer', () => {
    expect(liveStep({})).toBeUndefined()
  })
  it('stepOf uses the live step on a normal day only', () => {
    const step = liveStep({ step: { topic_name: 'Graphs', minutes: 30 } })!
    today.live = { data: { step } } as unknown as LiveToday
    expect(stepOf(today).title).toBe('Graphs')
    act.scenario('exam')
    expect(stepOf(today).title).not.toBe('Graphs')
  })
})

describe('proposals (C24, C25, T260 item 2)', () => {
  it('names the goal for change_goal', () => {
    const goals = goalNames({ goals: [{ id: 'GOAL_AI', name: 'AI engineer' }] })
    expect(proposalText({ id: 1, kind: 'change_goal', payload: { goal_id: 'GOAL_AI' } }, goals).what).toBe('Change your goal to AI engineer')
  })
  it('counts every live proposal, not just the first', () => {
    today.live = { proposalsLive: true, proposals: [{ id: 7 }, { id: 8 }, { id: 9 }] } as unknown as LiveToday
    expect(liveAsks(today)).toHaveLength(3)
    const base = waitingCount(today)
    act.change('live-8', 'approved')
    expect(waitingCount(today)).toBe(base - 1)
  })
  it('approve is ok only on status applied', async () => {
    reply(200, { status: 'applied', id: 7 })
    expect((await approveProposal(7)).ok).toBe(true)
  })
  it('approve shows the refusal on 404', async () => {
    reply(404, { detail: 'no such proposal' })
    expect(await approveProposal(7)).toMatchObject({ ok: false, error: 'no such proposal' })
  })
  it('approve does not flip on invalid, and says why', async () => {
    reply(200, { status: 'invalid', id: 7, blocked_by: 'prerequisite missing' })
    expect(await approveProposal(7)).toMatchObject({ ok: false, error: 'prerequisite missing' })
  })
  it('a stale approve comes back fresh, not approved', async () => {
    reply(200, { status: 'proposed', id: 12 })
    expect(await approveProposal(7)).toMatchObject({ ok: false, fresh: true })
  })
  it('decline sends the picked reason and is ok only on declined', async () => {
    const f = reply(200, { status: 'declined', id: 7 })
    expect((await declineProposal(7, 'not_enough_time')).ok).toBe(true)
    expect(JSON.parse(String(f.mock.calls[0]![1]!.body))).toEqual({ reason: 'not_enough_time' })
  })
  it('decline shows the error on a non-2xx', async () => {
    reply(404, { detail: 'no such proposal' })
    expect(await declineProposal(7, 'not_my_goal')).toMatchObject({ ok: false, error: 'no such proposal' })
  })
  it('reads a 422 validation list', async () => {
    reply(422, { detail: [{ msg: 'String should match pattern' }] })
    expect(await declineProposal(7, 'not_my_goal')).toMatchObject({ ok: false, error: 'String should match pattern' })
  })
  it('an unreachable server is an error, not a save', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('fetch failed') }))
    expect((await approveProposal(7)).ok).toBe(false)
  })
})

describe('nudges (C23)', () => {
  it('marks a nudge and reads the result', async () => {
    reply(200, { ok: true })
    expect((await markNudge(3, 'dismissed')).ok).toBe(true)
    reply(404, { detail: 'no such nudge' })
    expect(await markNudge(3, 'opened')).toMatchObject({ ok: false, error: 'no such nudge' })
  })
})

describe('week proof', () => {
  it('uses /rewards when it answered, with no made-up days', () => {
    today.live = { rewards: { streak: { this_week: { proof_days: 2, target: 5 } } } } as unknown as LiveToday
    expect(weekProof(today)).toEqual({ n: 2, target: 5, days: null })
  })
  it('falls back to the sample week', () => {
    expect(weekProof(today).days).not.toBeNull()
  })
})
