// @vitest-environment happy-dom
/* A turn that proposed a plan change draws it under the reply as one card: the change in plain words, Approve and
   Not now. Approve goes through the proposals route and tells the place on screen to read its plan again. */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Turn } from '@/mvp/dock'
import type { ProposalCard } from './api'

const calls = vi.hoisted(() => ({ approve: [] as number[], decline: [] as number[], open: [] as ProposalCard[] }))
vi.mock('./api', async (orig) => ({
  ...(await orig<typeof import('./api')>()),
  approveProposal: async (id: number) => (calls.approve.push(id), { status: 'applied', id }),
  declineProposal: async (id: number) => (calls.decline.push(id), { status: 'declined' }),
  openProposals: async () => calls.open
}))

import LiveReply from './LiveReply'
import { parseTurnStream } from './api'
import { proposalWords } from './Proposal'
import { screenOf } from './agent'

type Live = Extract<Turn, { kind: 'live' }>
const busy = (id: number): ProposalCard => ({
  id,
  kind: 'busy_day',
  status: 'proposed',
  payload: { date: '2026-10-24', minutes_free: 0, label: 'Hackathon' },
  busy: { on: '2026-10-24', minutes_free: 0, label: 'Hackathon', freed: 63, moved_to: [{ on: '2026-10-23', minutes: 33 }, { on: '2026-10-25', minutes: 30 }] }
})
const turn = (over: Partial<Live>): Live => ({ kind: 'live', state: 'done', text: 'I’ll keep Saturday 24 Oct free for your hackathon.', tools: ['propose_change'], shows: [], sources: [], fallback: false, ...over })

beforeEach(() => {
  calls.approve = []
  calls.decline = []
  calls.open = []
})
afterEach(cleanup)

describe('a proposed change in the sidebar', () => {
  it('says a busy day in plain words', () => {
    expect(proposalWords(busy(1))).toEqual({ title: 'Sat 24 Oct kept free for Hackathon', note: '1 h 3 of study moves to Fri 23 and Sun 25' })
    expect(proposalWords({ id: 2, kind: 'add_course', reason: 'Add Operating Systems', preview: { added: ['CSX09 (Operating Systems)'], week_changes: 3 } }))
      .toEqual({ title: 'Add Operating Systems', note: 'Adds CSX09 (Operating Systems) · 3 changes to this week' })
  })

  it('draws the turn’s proposal as one card and Approve calls the route, then refreshes the place', async () => {
    const changed = vi.fn()
    window.addEventListener('funda:plan-changed', changed)
    render(<LiveReply t={turn({ proposals: [busy(7)], proposed: true })} turnId="t1" />)
    expect(screen.getByRole('region', { name: 'Sat 24 Oct kept free for Hackathon' })).toBeTruthy()
    expect(screen.getByText('1 h 3 of study moves to Fri 23 and Sun 25')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /Approve/ }))
    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('Your plan has moved'))
    expect(calls.approve).toEqual([7])
    expect(changed).toHaveBeenCalledTimes(1)
    window.removeEventListener('funda:plan-changed', changed)
  })

  it('Not now declines it', async () => {
    render(<LiveReply t={turn({ proposals: [busy(8)], proposed: true })} turnId="t1" />)
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
    await waitFor(() => expect(screen.getByRole('status').textContent).toContain('Left as it was'))
    expect(calls.decline).toEqual([8])
  })

  it('reads the newest open proposal back when the stream carried none', async () => {
    calls.open = [busy(3), busy(9)]
    render(<LiveReply t={turn({ proposed: true })} turnId="t1" />)
    await waitFor(() => expect(screen.getAllByRole('region').length).toBe(1))
    fireEvent.click(screen.getByRole('button', { name: /Approve/ }))
    await waitFor(() => expect(calls.approve).toEqual([9]))
  })

  it('draws nothing when the turn proposed nothing', () => {
    render(<LiveReply t={turn({ tools: [] })} turnId="t1" />)
    expect(screen.queryByRole('button', { name: /Approve/ })).toBeNull()
  })

  it('reads a proposal from the stream: a proposal show, or propose_change that ran', () => {
    const line = (o: object) => `data: ${JSON.stringify(o)}`
    const raw = [
      line({ type: 'tool', name: 'propose_change', result: { change_id: 'chg-1', status: 'proposed' } }),
      line({ type: 'show', kind: 'proposal', data: { card: busy(5) } }),
      line({ type: 'text', delta: 'Kept free.' }),
      line({ type: 'done', turn_id: 't', cites: [], sources: [] })
    ].join('\n')
    const r = parseTurnStream(raw)
    expect(r.proposed).toBe(true)
    expect(r.proposals?.map((p) => p.id)).toEqual([5])
    expect(r.shows).toEqual([])
    const failed = parseTurnStream([line({ type: 'tool', name: 'propose_change', result: { error: 'blocked' } }), line({ type: 'text', delta: 'No.' }), line({ type: 'done' })].join('\n'))
    expect(failed.proposed).toBe(false)
  })

  it('names the place from the route, not only the /mvp hash', () => {
    window.history.replaceState({}, '', '/riffs/plan/v3?d=week')
    expect(screenOf()).toBe('plan')
    window.history.replaceState({}, '', '/mvp#notebook')
    expect(screenOf()).toBe('notebook')
  })
})
