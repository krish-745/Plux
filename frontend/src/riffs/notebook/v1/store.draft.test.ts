// @vitest-environment happy-dom
/* Make me notes and saves from other screens, live (r4 notebook): the draft is shown first, saved only on Accept. */
import { afterEach, describe, expect, it, vi } from 'vitest'

const toasts: string[] = []
vi.mock('@/base/glass', () => ({ toast: (m: string) => void toasts.push(m) }))
vi.mock('@/base/theme', () => ({ feel: () => {} }))

const ID = '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f'
const NEW = '11111111-2222-4333-8444-555555555555'
const ROW = { block_id: ID, version: 1, kind: 'own words', source_id: 'own-a', skill_id: 'sk.heap', author: 'student', content: { kind: 'own', text: 'heapify', home: 'ds' }, created_at: new Date().toISOString() }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })
const DRAFT = { status: 'proposed', missing_skill_ids: [], blocks: [{ kind: 'citation', author: 'verbatim', skill_id: 'sk.heap', source_id: 'src1', content: { text: 'A heap is a complete tree.', citation: 'CLRS ch6', passage_id: 'p1' } }] }

afterEach(() => vi.unstubAllGlobals())

describe('live Make me notes', () => {
  it('drafts from the kept skill ids, saves nothing, then saves the lines on Accept', async () => {
    vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {}, removeItem: () => {} })
    const nb = await import('./store')
    const { BOOKS } = await import('./data')
    const calls: { method: string; url: string; body?: any }[] = []
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const method = init?.method ?? 'GET'
      const body = init?.body ? JSON.parse(String(init.body)) : undefined
      calls.push({ method, url, body })
      if (url.endsWith('/notebook/draft')) return json(DRAFT)
      if (method === 'POST') return json({ ...ROW, block_id: NEW, kind: 'citation', author: 'verbatim', source_id: 'src1', content: body.content })
      return json([ROW])
    }))
    await nb.hydrate()
    await nb.makeNotes(BOOKS[0]!)
    const posts = calls.filter((c) => c.method === 'POST')
    expect(posts).toHaveLength(1)
    expect(posts[0]!.url).toMatch(/notebook\/draft$/)
    expect(posts[0]!.body).toEqual({ skill_ids: ['sk.heap'] })
    await nb.acceptNotes()
    const saved = calls.filter((c) => c.method === 'POST' && !c.url.endsWith('/draft'))
    expect(saved).toHaveLength(1)
    expect(saved[0]!.body).toMatchObject({ kind: 'citation', author: 'verbatim', skill_id: 'sk.heap', source_id: 'src1', content: { text: 'A heap is a complete tree.', cite: 'CLRS ch6', home: 'ds' } })
  })
})

describe('saves from other screens', () => {
  it('keeps one block per source, and falls back when the backend is down', async () => {
    const { saveExternal } = await import('./api')
    const b = { kind: 'own' as const, src: 'dock-1', skill: null, by: 'you' as const, text: 'x', from: 'dock' }
    vi.stubGlobal('fetch', vi.fn(async (_u: string, init?: RequestInit) => (init?.method === 'POST' ? json({ ...ROW, block_id: NEW, source_id: 'dock-1' }) : json([]))))
    expect(await saveExternal(b, 'U1')).toEqual({ state: 'saved', blockId: NEW })
    vi.stubGlobal('fetch', vi.fn(async () => json([{ ...ROW, source_id: 'dock-1' }])))
    expect(await saveExternal(b, 'U1')).toEqual({ state: 'already', blockId: ID })
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('down') }))
    expect(await saveExternal(b, 'U1')).toEqual({ state: 'offline' })
    vi.stubGlobal('fetch', vi.fn(async () => json({ detail: 'no' }, 422)))
    expect(await saveExternal(b, 'U1')).toMatchObject({ state: 'refused' })
  })
})
