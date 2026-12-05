import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const toasts: string[] = []
vi.mock('@/base/glass', () => ({ toast: (m: string) => void toasts.push(m) }))
vi.mock('@/base/theme', () => ({ feel: () => {} })) // Plux's cue paints the page on import; node has none

const ID = '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f'
const ROW = { block_id: ID, version: 1, kind: 'own words', source_id: 'own-a', skill_id: 'Heaps', author: 'student', content: { kind: 'own', text: 'heapify bottom-up', from: 'Typed just now', home: 'ds' }, created_at: new Date().toISOString() }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

/** A fake backend: GET list answers with `rows`, /history with every version, /versions with `versions(id)`. */
function backend(rows: any[], post: (body: any) => Response, o: { versions?: (id: string) => Response; del?: (id: string) => Response; list?: () => Response | Promise<Response> } = {}) {
  const calls: { method: string; url: string; body?: any }[] = []
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const body = init?.body ? JSON.parse(String(init.body)) : undefined
    calls.push({ method, url, body })
    if (method === 'POST') return post(body)
    if (method === 'DELETE') return o.del ? o.del(url.split('/').at(-1)!) : json({ deleted: url.split('/').at(-1) })
    if (url.endsWith('/versions')) {
      const id = url.split('/').at(-2)!
      return o.versions ? o.versions(id) : json(rows.filter((r) => r.block_id === id))
    }
    if (url.endsWith('/history')) return json(rows)
    return o.list ? o.list() : json(rows)
  }))
  return calls
}
const gets = (calls: { method: string; url: string }[], end: string) => calls.filter((c) => c.method === 'GET' && c.url.endsWith(end)).length

let nb: typeof import('./store')
beforeEach(async () => {
  vi.resetModules()
  toasts.length = 0
  vi.spyOn(console, 'warn').mockImplementation(() => {})
  nb = await import('./store')
})
afterEach(() => vi.unstubAllGlobals())

describe('notebook store, loading', () => {
  it('shows the sample when the backend is down', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('fetch failed') }))
    expect(await nb.hydrate()).toBe(false)
    expect(snapshot().status).toBe('sample')
    expect(snapshot().blocks.some((b) => b.id === 'b1')).toBe(true)
  })

  it('shows the sample when the dev proxy answers a dead backend (bare 500, no content-type)', async () => {
    const bare = new Response(new TextEncoder().encode('Internal Server Error'), { status: 500 })
    expect(bare.headers.get('content-type')).toBeNull()
    vi.stubGlobal('fetch', vi.fn(async () => bare))
    expect(await nb.hydrate()).toBe(false)
    expect(snapshot().status).toBe('sample')
  })

  it('a server error is not the sample: no fake notes, an error line, and no writes (review fix 1)', async () => {
    const calls = backend([], () => json({}), { list: () => new Response('Internal Server Error', { status: 500, headers: { 'content-type': 'text/plain', server: 'uvicorn' } }) })
    expect(await nb.hydrate()).toBe(false)
    expect(snapshot()).toMatchObject({ status: 'failed', blocks: [] })
    expect(snapshot().error).toBe('Your notebook didn’t load (500): Internal Server Error')
    expect(await nb.capture('heaps are trees', 'ds')).toBe(false)
    expect(toasts.at(-1)).toMatch(/didn’t load/)
    expect(snapshot().blocks).toEqual([])
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([])
  })

  it('a 404 for the student is not the sample either', async () => {
    backend([], () => json({}), { list: () => json({ detail: 'unknown student U9' }, 404) })
    await nb.hydrate()
    expect(snapshot()).toMatchObject({ status: 'failed', blocks: [], error: 'Your notebook didn’t load (404): unknown student U9' })
  })

  it('a fresh student is live and empty, not the sample', async () => {
    backend([], () => json({}))
    expect(await nb.hydrate()).toBe(true)
    expect(snapshot().status).toBe('live')
    expect(snapshot().blocks).toEqual([])
  })

  it('loads blocks and the whole History in one GET each, no per-block fan-out (review fix 2)', async () => {
    const V2 = { ...ROW, version: 2, content: { ...ROW.content, text: 'heapify is O(n)' } }
    const calls = backend([V2], () => json({}))
    vi.mocked(fetch).mockImplementation(async (url: any) => (calls.push({ method: 'GET', url }), json(String(url).endsWith('/history') ? [ROW, V2] : [V2])))
    await nb.hydrate()
    expect(snapshot().blocks.map((b) => b.text)).toEqual(['heapify is O(n)'])
    expect(snapshot().versions.map((v) => v.n)).toEqual([2, 1])
    expect(gets(calls, '/history')).toBe(1)
    expect(gets(calls, '/versions')).toBe(0)
  })

  it('a failed History GET still shows the blocks', async () => {
    backend([ROW], () => json({}))
    vi.mocked(fetch).mockImplementation(async (url: any) => (String(url).endsWith('/history') ? json({ detail: 'x' }, 500) : json([ROW])))
    expect(await nb.hydrate()).toBe(true)
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
    expect(snapshot().versions).toHaveLength(1)
  })
})

describe('notebook store, live writes', () => {
  it('capture changes the screen only after a 2xx, and History updates with no extra GET', async () => {
    const calls = backend([], (body) => json({ ...ROW, block_id: '11111111-2222-4333-8444-555555555555', source_id: body.source_id, content: body.content }))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.body).toMatchObject({ kind: 'own words', author: 'student', skill_id: 'Heaps', content: { text: 'heaps are trees', home: 'ds' } })
    expect(post.body.block_id).toBeUndefined()
    expect(snapshot().blocks.map((b) => b.text)).toEqual(['heaps are trees'])
    expect(snapshot().versions).toHaveLength(1)
    expect(gets(calls, '/history')).toBe(1)
  })

  it('a refused capture leaves the notebook as it was and says why', async () => {
    backend([], () => json({ detail: 'unknown student U9' }, 404))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(false)
    expect(snapshot().blocks).toEqual([])
    expect(toasts.at(-1)).toBe('Not saved (404): unknown student U9')
  })

  it('edit re-reads the versions, POSTs the block_id, and swaps in the new version only after a 2xx', async () => {
    const calls = backend([ROW], (body) => json({ ...ROW, version: 2, content: body.content }))
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'heapify is O(n)')).toBe(true)
    expect(gets(calls, `/${ID}/versions`)).toBe(1)
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({ block_id: ID, kind: 'own words', content: { text: 'heapify is O(n)' } })
    expect(snapshot().blocks[0]!.text).toBe('heapify is O(n)')
    expect(snapshot().versions.map((v) => v.n)).toEqual([2, 1])
  })

  it('an edit is refused when someone saved a newer version, and the newer words show (review fix 4)', async () => {
    const V2 = { ...ROW, version: 2, content: { ...ROW.content, text: 'changed in another tab' } }
    const calls = backend([ROW], () => json({}), { versions: () => json([ROW, V2]) })
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'my words')).toBe(false)
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
    expect(snapshot().blocks[0]!.text).toBe('changed in another tab')
    expect(toasts.at(-1)).toMatch(/changed somewhere else/)
  })

  it('an edit of a block deleted elsewhere is refused with the server’s reason', async () => {
    const calls = backend([ROW], () => json({}), { versions: () => json({ detail: 'no such notebook block' }, 404) })
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'my words')).toBe(false)
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
    expect(toasts.at(-1)).toBe('Not saved (404): no such notebook block')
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

  it('remove DELETEs the block and changes the screen only after a 2xx', async () => {
    const calls = backend([ROW], () => json({}))
    await nb.hydrate()
    expect(await nb.removeBlock(ID)).toBe(true)
    expect(calls.filter((c) => c.method === 'DELETE').map((c) => c.url)).toEqual([`/api/students/S028/notebook/${ID}`])
    expect(snapshot().blocks).toEqual([])
    expect(snapshot().versions).toEqual([])
  })

  it('a refused remove keeps the line and says why', async () => {
    backend([ROW], () => json({}), { del: () => json({ detail: 'no such notebook block' }, 404) })
    await nb.hydrate()
    expect(await nb.removeBlock(ID)).toBe(false)
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
    expect(toasts.at(-1)).toBe('Not removed (404): no such notebook block')
  })

  it('never sends sample items or writes without a route', async () => {
    const calls = backend([ROW], () => json({}))
    await nb.hydrate()
    nb.receive(0)
    nb.restore(0)
    await nb.removeBlock('b1')
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([])
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
  })

  it('live blocks are never written to localStorage (review fix 5)', async () => {
    const setItem = vi.fn()
    vi.stubGlobal('localStorage', { getItem: () => null, setItem, removeItem: () => {} })
    backend([ROW], (body) => json({ ...ROW, block_id: body.block_id ?? '11111111-2222-4333-8444-555555555555', version: body.block_id ? 2 : 1, content: body.content }))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    expect(await nb.editBlock(ID, 'heapify is O(n)')).toBe(true)
    expect(await nb.removeBlock(ID)).toBe(true)
    expect(snapshot().status).toBe('live')
    expect(setItem).not.toHaveBeenCalled()
    nb.makeMix(['ds', 'os', 'cn'] as never)
    expect(setItem.mock.calls.map((c) => c[0])).toEqual(['riff-notebook-v1-mixes'])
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
