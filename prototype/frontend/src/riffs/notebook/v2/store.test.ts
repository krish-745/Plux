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

  it('strict mode: a failed /model or /plan/semester still opens the notebook with its blocks (demo, 6 Dec)', async () => {
    const { setStrictLive } = await import('@/api/client')
    setStrictLive(true)
    const four = [1, 2, 3, 4].map((i) => ({ ...ROW, block_id: `3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5${i}`, source_id: `own-${i}` }))
    backend(four, () => json({}))
    vi.mocked(fetch).mockImplementation(async (url: any) => {
      const u = String(url)
      if (u.endsWith('/model') || u.includes('/plan/semester')) return json({ detail: 'x' }, 500)
      return json(u.endsWith('/mixes') ? [] : four)
    })
    try {
      expect(await nb.hydrate()).toBe(true)
      expect(snapshot().status).toBe('live')
      expect(snapshot().blocks).toHaveLength(4)
    } finally {
      setStrictLive(false)
    }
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

  it('an edit reaches the changes tray, and a removal tells the rest of the app (T297/T298 integration)', async () => {
    const edits = await import('@/mvp/notebook-edits')
    const before = edits.edits.list.length
    const seen: [string, boolean][] = []
    edits.onRemoval((src, gone) => void seen.push([src, gone]))
    backend([ROW], (body) => json({ ...ROW, version: 2, content: body.content }))
    await nb.hydrate()
    expect(await nb.editBlock(ID, 'heapify is O(n)')).toBe(true)
    expect(edits.edits.list.slice(before).map((e) => [e.block, e.before, e.after])).toEqual([[ID, 'heapify bottom-up', 'heapify is O(n)']])
    expect(await nb.removeBlock(ID)).toBe(true)
    expect(await nb.bringBack(ID)).toBe(true)
    expect(seen).toEqual([['own-a', true], ['own-a', false]])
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

  it('remove is a new version marked removed, never a DELETE; the screen changes only after a 2xx (NB-05, NB-10)', async () => {
    const calls = backend([ROW], (body) => json({ ...ROW, version: 2, content: body.content }))
    await nb.hydrate()
    expect(await nb.removeBlock(ID)).toBe(true)
    expect(calls.filter((c) => c.method === 'DELETE')).toEqual([])
    const post = calls.find((c) => c.method === 'POST')!
    expect(post.body).toMatchObject({ block_id: ID, author: 'student', content: { text: 'heapify bottom-up', removed: true } })
    expect(post.body.content.what).toMatch(/^Removed/)
    expect(snapshot().blocks).toEqual([])
    expect(snapshot().removed.map((b) => b.id)).toEqual([ID])
    expect(snapshot().versions[0]!.what).toMatch(/^Removed/)
  })

  it('bring back writes the same words as the next version, and the block returns', async () => {
    const calls = backend([ROW], (body) => json({ ...ROW, version: body.content.removed ? 2 : 3, content: body.content }))
    await nb.hydrate()
    await nb.removeBlock(ID)
    expect(await nb.bringBack(ID)).toBe(true)
    const back = calls.filter((c) => c.method === 'POST').at(-1)!
    expect(back.body.content.removed).toBeUndefined()
    expect(back.body.content.text).toBe('heapify bottom-up')
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
    expect(snapshot().removed).toEqual([])
  })

  it('a row whose newest version is removed loads into Removed, not the book', async () => {
    backend([{ ...ROW, version: 2, content: { ...ROW.content, removed: true } }], () => json({}))
    await nb.hydrate()
    expect(snapshot().blocks).toEqual([])
    expect(snapshot().removed.map((b) => b.id)).toEqual([ID])
  })

  it('a refused remove keeps the line and says why', async () => {
    backend([ROW], () => json({ detail: 'no such notebook block' }, 404))
    await nb.hydrate()
    expect(await nb.removeBlock(ID)).toBe(false)
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
    expect(snapshot().removed).toEqual([])
    expect(toasts.at(-1)).toBe('Not saved (404): no such notebook block')
  })

  it('a save that cannot reach the server stays on screen as Not saved yet, then sends', async () => {
    let up = false
    const calls = backend([], (body) => (up ? json({ ...ROW, block_id: '11111111-2222-4333-8444-555555555555', content: body.content }) : (() => { throw new TypeError('fetch failed') })()))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    expect(snapshot().blocks.map((b) => [b.text, b.unsent])).toEqual([['heaps are trees', true]])
    up = true
    await nb.flushUnsent()
    expect(snapshot().blocks.map((b) => [b.id, b.unsent])).toEqual([['11111111-2222-4333-8444-555555555555', undefined]])
    expect(calls.filter((c) => c.method === 'POST')).toHaveLength(2)
  })

  it('a refusal is not queued: it says why and nothing is kept', async () => {
    backend([], () => json({ detail: 'bad kind' }, 422))
    await nb.hydrate()
    expect(await nb.capture('x y z', 'ds')).toBe(false)
    expect(snapshot().blocks).toEqual([])
    expect(toasts.at(-1)).toBe('Not saved (422): bad kind')
  })

  it('only courses with a saved block are books; goals stay', async () => {
    backend([ROW], () => json({}))
    await nb.hydrate()
    const ids = nb.shelfBooks(snapshot()).map((b) => b.id)
    expect(ids).toContain('ds')
    expect(ids).toContain('goal')
    expect(ids).not.toContain('os')
    expect(ids).not.toContain('db')
  })

  it('due comes from the engine data, and a live mistake has no label without it', async () => {
    const q = { ...ROW, kind: 'question', skill_id: 'Recursion', content: { kind: 'question', text: 'Q?', home: 'algo', due: 'Fixture label' } }
    backend([q], () => json({}))
    await nb.hydrate()
    const b = () => snapshot().blocks[0]!
    expect(nb.dueOf(snapshot(), b())).toBeUndefined()
    nb.setEngineDue({ Recursion: 'Tomorrow’s deck' })
    expect(nb.dueOf(snapshot(), b())).toBe('Tomorrow’s deck')
  })

  it('never sends sample items or writes without a route', async () => {
    const calls = backend([ROW], () => json({}))
    await nb.hydrate()
    nb.receive(0)
    await nb.removeBlock('b1')
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([])
    expect(snapshot().blocks.map((b) => b.id)).toEqual([ID])
  })

  it('live blocks are never written to localStorage, except the unsent queue (NB-10)', async () => {
    const setItem = vi.fn()
    vi.stubGlobal('localStorage', { getItem: () => null, setItem, removeItem: () => {} })
    backend([ROW], (body) => json({ ...ROW, block_id: body.block_id ?? '11111111-2222-4333-8444-555555555555', version: body.block_id ? 2 : 1, content: body.content }))
    await nb.hydrate()
    expect(await nb.capture('heaps are trees', 'ds')).toBe(true)
    expect(await nb.editBlock(ID, 'heapify is O(n)')).toBe(true)
    expect(await nb.removeBlock(ID)).toBe(true)
    expect(snapshot().status).toBe('live')
    expect(setItem).not.toHaveBeenCalled()
    await nb.makeMix(['ds', 'os', 'cn'] as never)
    expect(setItem).not.toHaveBeenCalled()
  })
})

describe('notebook store, Make me notes (live)', () => {
  it('drafts by topic id and files each line under its topic name', async () => {
    const draftOut = { status: 'proposed', missing_skill_ids: ['carbon_tax'], blocks: [{ kind: 'citation', author: 'verbatim', skill_id: 'cap_and_trade', source_id: 's1', content: { text: 'Permits are traded.', passage_id: 'p1', citation: 'HSX49 notes · p. 3' } }] }
    const calls = backend([], () => json(draftOut))
    await nb.hydrate()
    const data = await import('./data')
    data.setLiveBooks([{ id: 'HSX49', title: 'Envi. Economics', kind: 'course', code: 'HSX 49', order: ['Cap-and-trade permit markets', 'Carbon tax'], ids: ['cap_and_trade', 'carbon_tax'] }])
    nb.makeNotes(data.BOOKS[0]!)
    await vi.waitFor(() => expect(snapshot().draft).toBeTruthy())
    expect(calls.find((c) => c.url.endsWith('/notebook/draft'))!.body).toEqual({ skill_ids: ['cap_and_trade', 'carbon_tax'] })
    expect(snapshot().draft!.parts.map((p) => [p.skill, p.lines.map((l) => l.text)])).toEqual([['Cap-and-trade permit markets', ['Permits are traded.']]])
  })
})

describe('notebook store, edit by asking (NB-05, NB-10)', () => {
  const AVL = { ...ROW, block_id: '4f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f', kind: 'text', author: 'verbatim', skill_id: 'AVL rotations', content: { kind: 'text', text: 'An AVL tree rebalances with rotations. Rotations are kind of tricky and there are four of them which is a lot to remember. Left-left needs a right rotation.', from: 'Board', home: 'ds' } }
  const live = (rows: any[]) => backend(rows, (body) => json({ ...AVL, ...body, version: 2 }))

  it('a dock request with a notebook open makes ONE proposal and writes nothing', async () => {
    const calls = live([AVL])
    await nb.hydrate()
    nb.setOpenBook('ds')
    nb.askFromDock('make the tree part shorter')
    expect(snapshot().proposal).toMatchObject({ book: 'ds', items: [{ id: AVL.block_id }] })
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
  })

  it('with no notebook open, the dock request is the dock’s own', async () => {
    live([AVL])
    await nb.hydrate()
    nb.setOpenBook(null)
    nb.askFromDock('make the tree part shorter')
    expect(snapshot().proposal).toBeNull()
  })

  it('does nothing while the notebook is closed for a check', async () => {
    const lock = await import('@/mvp/notebook-lock')
    live([AVL])
    await nb.hydrate()
    nb.setOpenBook('ds')
    lock.lockNotebook('check')
    nb.askFromDock('make the tree part shorter')
    lock.resetNotebookLock()
    expect(snapshot().proposal).toBeNull()
  })

  it('Accept writes a new version authored by Plux', async () => {
    const calls = live([AVL])
    await nb.hydrate()
    nb.setOpenBook('ds')
    nb.askFromDock('make the tree part shorter')
    await nb.acceptProposal()
    const post = calls.filter((c) => c.method === 'POST').at(-1)!
    expect(post.body).toMatchObject({ block_id: AVL.block_id, author: 'plux', content: { text: 'An AVL tree rebalances with rotations. Left-left needs a right rotation.' } })
    expect(snapshot().proposal).toBeNull()
    expect(snapshot().blocks[0]!.by).toBe('plux')
  })

  it('Decline changes nothing', async () => {
    const calls = live([AVL])
    await nb.hydrate()
    nb.setOpenBook('ds')
    nb.askFromDock('make the tree part shorter')
    nb.declineProposal()
    expect(snapshot().proposal).toBeNull()
    expect(calls.filter((c) => c.method === 'POST')).toEqual([])
  })

  it('a proposal whose block changed meanwhile is dropped as out of date, never applied', async () => {
    const calls = live([AVL])
    await nb.hydrate()
    nb.setOpenBook('ds')
    nb.askFromDock('make the tree part shorter')
    await nb.editBlock(AVL.block_id, 'My own words about trees.')
    expect(snapshot().proposal).toBeNull()
    expect(toasts.some((t) => /out of date/.test(t))).toBe(true)
    expect(calls.filter((c) => c.method === 'POST')).toHaveLength(1) // only the edit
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
