// @vitest-environment happy-dom
/* In a browser the store starts in `loading`; node has no window, so this one runs with a DOM. */
import { afterEach, describe, expect, it, vi } from 'vitest'

const toasts: string[] = []
vi.mock('@/base/glass', () => ({ toast: (m: string) => void toasts.push(m) }))
vi.mock('@/base/theme', () => ({ feel: () => {} })) // the real one paints the page when it loads; this test only needs the store
vi.mock('@/base/ds/Notebook', () => ({ MASTERY_WORD: {} })) // data.ts re-exports one word list from the design-system component; loading its React and CSS took over a second

const ID = '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f'
const ROW = { block_id: ID, version: 1, kind: 'own words', source_id: 'own-a', skill_id: 'Heaps', author: 'student', content: { kind: 'own', text: 'heapify bottom-up', home: 'ds' }, created_at: new Date().toISOString() }
const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })

afterEach(() => vi.unstubAllGlobals())

describe('notebook store, before the load settles (review fix 3)', () => {
  it('refuses capture and edit while loading, and writes nothing to this browser', async () => {
    const setItem = vi.fn()
    vi.stubGlobal('localStorage', { getItem: () => null, setItem, removeItem: () => {} })
    const nb = await import('./store')
    let answer!: (r: Response) => void
    const calls: string[] = []
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => {
      calls.push(`${init?.method ?? 'GET'} ${url}`)
      if (init?.method === 'POST') return Promise.resolve(json({ ...ROW, block_id: '11111111-2222-4333-8444-555555555555', source_id: 'own-b', content: JSON.parse(String(init.body)).content }))
      return url.endsWith('/notebook') ? new Promise<Response>((r) => (answer = r)) : Promise.resolve(json([ROW]))
    }))
    const loading = nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(false)
    expect(await nb.editBlock(ID, 'x')).toBe(false)
    expect(toasts.at(-1)).toMatch(/still opening/)
    answer(json([ROW]))
    expect(await loading).toBe(true)
    expect(calls.filter((c) => !c.startsWith('GET'))).toEqual([])
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    expect(calls.filter((c) => c.startsWith('POST'))).toHaveLength(1)
    expect(setItem.mock.calls.filter(([k]) => String(k).startsWith('riff-notebook'))).toEqual([])
  })
})
