import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('api', () => {
  it('gives null when the backend is off', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('fetch failed')))
    expect(await api('/api/admin/status')).toBeNull()
  })
  it('gives null on an error status and the body on ok', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(new Response('no', { status: 500 })).mockResolvedValueOnce(Response.json({ ok: true })))
    expect(await api('/api/x')).toBeNull()
    expect(await api('/api/x')).toEqual({ ok: true })
  })
})
