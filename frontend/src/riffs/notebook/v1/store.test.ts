import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const toasts: string[] = []
vi.mock('@/base/glass', () => ({ toast: (m: string) => void toasts.push(m) }))

const ID = '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f'
const ROW = { block_id: ID, version: 1, kind: 'own words', source_id: 'own-a', skill_id: 'Heaps', author: 'student', content: { kind: 'own', text: 'heapify bottom-up', from: 'Typed just now', home: 'ds' }, created_at: new Date().toISOString() }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

/** A fake backend: GET answers with `rows`, POST with `post()`. */
function backend(rows: unknown[], post: (body: any) => Response) {
  const calls: { method: string; url: string; body?: any }[] = []
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const body = init?.body ? JSON.parse(String(init.body)) : undefined
    calls.push({ method, url, body })
    if (method === 'POST') return post(body)
    if (url.endsWith('/versions')) return json([rows.find((r: any) => url.includes(r.block_id))])
    return json(rows)
  }))
  return calls
}

let nb: typeof import('./store')
beforeEach(async () => {
  vi.resetModules()
  toasts.length = 0
  vi.spyOn(console, 'warn').mockImplementation(() => {})
  nb = await import('./store')
})
afterEach(() => vi.unstubAllGlobals())

describe('notebook store, live', () => {
  it('shows the sample when the backend is down', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('fetch failed') }))
    expect(await nb.hydrate()).toBe(false)
    expect(snapshot().live).toBeFalsy()
    expect(snapshot().blocks.some((b) => b.id === 'b1')).toBe(true)
  })

  it('a fresh student is live and empty, not the sample', async () => {
    backend([], () => json({}))
    expect(await nb.hydrate()).toBe(true)
    expect(snapshot().live).toBe(true)
    expect(snapshot().blocks).toEqual([])
  })

  it('loads live blocks and their versions', async () => {
    const calls = backend([ROW], () => json({}))
    await nb.hydrate()
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
    expect(snapshot().versions).toHaveLength(1)
    expect(calls.some((c) => c.url.endsWith(`/notebook/${ID}/versions`))).toBe(true)
  })

  it('capture changes the screen only after a 2xx', async () => {
    const calls = backend([], (body) => json({ ...ROW, block_id: '11111111-2222-4333-8444-555555555555', source_id: body.source_id, content: body.content }))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.body).toMatchObject({ kind: 'own words', author: 'student', skill_id: 'Heaps', content: { text: 'heaps are trees', home: 'ds' } })
    expect(post.body.block_id).toBeUndefined()
    expect(snapshot().blocks.map((b) => b.text)).toEqual(['heaps are trees'])
  })

  it('a refused capture leaves the notebook as it was and says why', async () => {
    backend([], () => json({ detail: 'unknown student U9' }, 404))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(false)
    expect(snapshot().blocks).toEqual([])
    expect(toasts.at(-1)).toBe('Not saved (404): unknown student U9')
  })

  it('edit POSTs the block_id and swaps in the new version only after a 2xx', async () => {
    const calls = backend([ROW], (body) => json({ ...ROW, version: 2, content: body.content }))
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'heapify is O(n)')).toBe(true)
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({ block_id: ID, kind: 'own words', content: { text: 'heapify is O(n)' } })
    expect(snapshot().blocks[0]!.text).toBe('heapify is O(n)')
  })

  it('an edit of a row another screen saved keeps its content and source', async () => {
    const up = { ...ROW, kind: 'text', source_id: null, skill_id: null, content: { text: 'from a file', filename: 'n.txt', data_base64: 'eA==' } }
    const calls = backend([up], (body) => json({ ...up, version: 2, content: body.content }))
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'fixed')).toBe(true)
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({ block_id: ID, kind: 'text', source_id: null, skill_id: null, author: 'student', content: { text: 'fixed', filename: 'n.txt', data_base64: 'eA==' } })
  })

  it('a refused edit keeps the old words', async () => {
    backend([ROW], () => json({ detail: [{ msg: 'bad kind' }] }, 422))
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'new words')).toBe(false)
    expect(snapshot().blocks[0]!.text).toBe('heapify bottom-up')
    expect(toasts.at(-1)).toBe('Not saved (422): bad kind')
  })

  it('never POSTs sample items or writes without a route', async () => {
    const calls = backend([ROW], () => json({}))
    await nb.hydrate()
    nb.receive(0)
    nb.removeBlock(ID)
    nb.restore(0)
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
  })
})

describe('notebook store, sample', () => {
  it('sample edits are refused, sample capture stays local', async () => {
    const calls = backend([], () => json({}))
    expect(await nb.editBlock('b7', 'x')).toBe(false)
    expect(await nb.capture('a line on heaps', 'ds')).toBe(true)
    expect(calls).toEqual([])
  })
})

/** The store's current state, read the way the screen reads it. */
function snapshot() {
  let s: import('./store').NbState | undefined
  const { renderToString } = require('react-dom/server') as typeof import('react-dom/server')
  const React = require('react') as typeof import('react')
  renderToString(React.createElement(() => ((s = nb.useNb()), null)))
  return s!
}
