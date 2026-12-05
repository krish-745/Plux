import { afterEach, describe, expect, it, vi } from 'vitest'
import { approveProposal, declineProposal, whyFailed } from './api'

const res = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body, text: async () => JSON.stringify(body) }) as unknown as Response
afterEach(() => vi.unstubAllGlobals())

describe('Today proposal answers', () => {
  it('approve and decline post to the server and hand back its answer', async () => {
    const f = vi.fn(async () => res(200, { status: 'approved' }))
    vi.stubGlobal('fetch', f)
    await expect(approveProposal(7)).resolves.toEqual({ status: 'approved' })
    await declineProposal(7)
    const calls = f.mock.calls as unknown as [string, RequestInit][]
    expect(calls[0]![0]).toMatch(/\/proposals\/7\/approve$/)
    expect(calls[1]![0]).toMatch(/\/proposals\/7\/decline$/)
    expect(JSON.parse(String(calls[1]![1].body))).toEqual({ reason: 'something_else' })
  })
  it('a refusal rejects, and whyFailed carries the server\'s message', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => res(409, { detail: 'proposal already answered' })))
    const e = await approveProposal(7).catch((x) => x)
    expect(whyFailed(e)).toBe('409: proposal already answered')
    expect(whyFailed(new TypeError('x'))).toBe('the server didn’t answer')
  })
})
