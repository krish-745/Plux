// @vitest-environment happy-dom
/* Review fix 1 (round 3): rooms only /mvp draws open without the Arena record. */
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import Arena from './Arena'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

beforeEach(() => {
  vi.spyOn(console, 'warn').mockImplementation(() => undefined)
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  location.hash = ''
})

describe('v1 Arena routes', () => {
  it('#arena/rapid opens while GET /arena fails', async () => {
    const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (/\/arena$/.test(url)) return Promise.reject(new TypeError('fetch failed'))
      if (/rapid-fire\/next$/.test(url) && init?.method === 'POST')
        return json({ done: false, progress: { asked: 0, min: 3, max: 8 }, topic: { name: 'Heaps' }, question: { item_id: 'q', format: 'mcq', text: 'Which is linear?', options: ['O(n)', 'O(n²)'] } })
      return json({ detail: 'not here' }, 404)
    })
    vi.stubGlobal('fetch', fetch)
    location.hash = 'arena/rapid'
    await act(async () => {
      render(<Arena />)
    })
    expect(await screen.findByText('Which is linear?')).toBeTruthy()
    expect(screen.queryByText('Your record didn’t load.')).toBeNull()
  })

  it('a room that reads the record still waits for it (the mock says the record failed)', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('fetch failed'))))
    location.hash = 'arena/mock'
    await act(async () => {
      render(<Arena />)
    })
    expect(await screen.findByText('Your record didn’t load.')).toBeTruthy()
  })
})
