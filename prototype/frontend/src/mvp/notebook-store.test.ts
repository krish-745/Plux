import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fromRow, type Row } from '@/riffs/notebook/v1/api'
import { trayItems, trayUndo } from './tray'
import { capture, recordEdit, isStored, isUnsent, mistakeFor, notebook, resetNotebook, retryUnsent, saveItemMistake, saveLessonLine, saveLine, saveMistake, saveScene, saveTypedMistake, saveSide, saveTurn, toBody, unkeep } from './notebook'

/** A tiny stand-in for /api/students/{sid}/notebook: lists, saves and deletes rows. */
function server() {
  const rows: Row[] = []
  const state = { down: false, posts: 0 }
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (state.down) throw new TypeError('network')
    const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'content-type': 'application/json' } })
    const method = init?.method ?? 'GET'
    if (method === 'GET') return json(rows)
    if (method === 'POST') {
      state.posts++
      const b = JSON.parse(String(init!.body))
      const row: Row = { block_id: `00000000-0000-4000-8000-${String(rows.length + 1).padStart(12, '0')}`, version: 1, kind: b.kind, source_id: b.source_id, skill_id: b.skill_id, author: b.author, content: b.content, created_at: new Date().toISOString() }
      rows.push(row)
      return json(row)
    }
    const id = url.split('/').pop()
    const i = rows.findIndex((r) => r.block_id === id)
    if (i >= 0) rows.splice(i, 1)
    return json({ deleted: id })
  })
  vi.stubGlobal('fetch', fetchMock)
  return { rows, state, fetchMock }
}
const settle = () => new Promise((r) => setTimeout(r, 0))

beforeEach(() => resetNotebook())
afterEach(() => vi.unstubAllGlobals())

describe('one Notebook: every save writes to the server (T297)', () => {
  it('sends a Board line, a scene and a /btw answer as the backend’s five kinds, with the right authors', async () => {
    const s = server()
    saveLine('board-a', 'Walk up from the new node.', 'AVL rotations')
    saveScene('bst', 'Search tree, 8 at the root', 'BST insert')
    saveSide('btw-why', 'Why? Because.', null)
    await settle(); await settle(); await settle()
    expect(s.rows.map((r) => [r.kind, r.author, r.source_id])).toEqual([['text', 'verbatim', 'board-a'], ['scene', 'verbatim', 'scene-bst'], ['citation', 'verbatim', 'btw-why']])
    expect(isStored('board-a')).toBe(true)
    expect(isUnsent('board-a')).toBe(false)
    expect(fromRow(s.rows[0]!).text).toBe('Walk up from the new node.')
  })

  it('shows a mock mistake on the server after a reload: the row reads back as a question with both answers', async () => {
    const s = server()
    saveMistake({ id: 'q9', q: 'Which rotation fixes left-left?', skill: 'AVL rotations', options: ['Left', 'Right'], right: 1 } as never, 0)
    await settle(); await settle()
    const b = fromRow(s.rows[0]!)
    expect([b.kind, b.yours, b.right, b.skill]).toEqual(['question', 'Left', 'Right', 'AVL rotations'])
  })

  it('saves a typed mock answer as the words typed, with the right answer the server showed', async () => {
    const s = server()
    saveTypedMistake({ id: 'q-num', q: 'How many leaves has a full binary tree of 15 nodes?', skill: 'Trees' }, ' 7 ', '8')
    saveTypedMistake({ id: 'q-blank', q: 'Blank one', skill: null }, '', undefined)
    await settle(); await settle(); await settle()
    expect(s.rows.map((r) => [r.source_id, r.content!.yours, r.content!.right])).toEqual([['q-num', ' 7 ', '8'], ['q-blank', 'No answer', undefined]])
  })

  it('keeps one block when the same source is saved twice, here and on the server', async () => {
    const s = server()
    expect(saveLine('board-x', 'a', null)).toBe(true)
    expect(saveLine('board-x', 'a', null)).toBe(false)
    await settle(); await settle()
    // another tab already holds the source: the server copy is reused, not doubled
    notebook.blocks = notebook.blocks.filter((b) => b.src !== 'board-x')
    saveLine('board-x', 'a', null)
    await settle(); await settle()
    expect(s.rows.filter((r) => r.source_id === 'board-x')).toHaveLength(1)
    expect(isStored('board-x')).toBe(true)
  })

  it('keeps a failed save as "Not saved yet" and retries it until the server takes it', async () => {
    const s = server()
    s.state.down = true
    saveLine('board-y', 'kept offline', 'Heaps')
    await settle(); await settle()
    expect(isUnsent('board-y')).toBe(true)
    expect(s.rows).toHaveLength(0)
    s.state.down = false
    expect(await retryUnsent()).toBe(1)
    expect(isStored('board-y')).toBe(true)
    expect(s.rows).toHaveLength(1)
  })

  it('a refusal also stays unsent, and nothing is lost', async () => {
    server()
    vi.stubGlobal('fetch', vi.fn(async (_u: string, init?: RequestInit) => (init?.method === 'POST' ? new Response('{"detail":"no"}', { status: 422, headers: { 'content-type': 'application/json' } }) : new Response('[]', { status: 200, headers: { 'content-type': 'application/json' } }))))
    saveLine('board-z', 'x', null)
    await settle(); await settle()
    expect(isUnsent('board-z')).toBe(true)
  })

  it('Undo takes a sent block off the server too', async () => {
    const s = server()
    const b = capture('heapify goes bottom-up')
    await settle(); await settle()
    expect(s.rows.map((r) => [r.kind, r.author])).toEqual([['own words', 'student']])
    expect(await unkeep(b.src)).toBe(true)
    expect(s.rows).toHaveLength(0)
    expect(isStored(b.src)).toBe(false)
  })

  it('saves a Plux turn word for word: citation with its cites, text without, first retrieved skill else Loose', async () => {
    const s = server()
    saveTurn({ id: 'turn-1', text: 'Rotate right.', cites: ['Lecture 14'], skills: ['AVL rotations', 'Heaps'] })
    saveTurn({ id: 'turn-2', text: 'Try it.' })
    await settle(); await settle(); await settle()
    expect(s.rows.map((r) => [r.kind, r.author, r.skill_id, r.source_id])).toEqual([['citation', 'verbatim', 'AVL rotations', 'turn-1'], ['text', 'verbatim', null, 'turn-2']])
    expect(toBody(notebook.blocks.find((b) => b.src === 'turn-1')!).content.cite).toBe('Lecture 14')
  })
})

describe('Today mistakes (NB-04, NB-07)', () => {
  it('a wrong deck answer saves a question block with the item, the answer, the right one and the solution', async () => {
    const s = server()
    saveItemMistake({ item: 'q-77', skill: 'Hashing', text: 'Load factor of 6 keys in 8 slots?', yours: '0.5', right: '0.75', options: ['0.5', '0.75', 'Don’t know'], says: '6 / 8 = 0.75.' })
    await settle(); await settle()
    const b = fromRow(s.rows[0]!)
    expect([s.rows[0]!.kind, s.rows[0]!.source_id, b.yours, b.right, s.rows[0]!.content!.solution]).toEqual(['question', 'item-q-77', '0.5', '0.75', '6 / 8 = 0.75.'])
  })

  it('a saved mistake with options is what comes back first for its skill', () => {
    server()
    saveItemMistake({ item: 'q-78', skill: 'Hashing', text: 'Q?', yours: 'a', right: 'b', options: ['a', 'b', 'Don’t know'] })
    expect(mistakeFor('Hashing')?.ask).toEqual({ options: ['a', 'b'], right: 1 })
    expect(mistakeFor('Heaps')).toBeUndefined()
  })
})

describe('the changes tray lists Notebook saves and edits with Undo (NAV-03)', () => {
  it('a save shows as done by you, says Not saved yet while unsent, and Undo takes it away', async () => {
    const s = server()
    s.state.down = true
    saveLine('board-t', 'Walk up from the new node.', null)
    await settle(); await settle()
    let it = trayItems().find((x) => x.id === 'nbs-board-t')!
    expect([it.kind, it.state, it.you, it.why]).toEqual(['notebook', 'done', true, 'Not saved yet. It will try again.'])
    s.state.down = false
    await retryUnsent()
    it = trayItems().find((x) => x.id === 'nbs-board-t')!
    expect(it.why).toBe('Saved from the Board')
    trayUndo(it)
    await settle(); await settle()
    expect(trayItems().some((x) => x.id === 'nbs-board-t')).toBe(false)
    expect(s.rows).toHaveLength(0)
  })

  it('an edit made on the Notebook screen is listed, and Undo writes the old words back as a new version', async () => {
    const s = server()
    s.rows.push({ block_id: '00000000-0000-4000-8000-0000000000aa', version: 1, kind: 'own words', source_id: 'own-1', skill_id: null, author: 'student', content: { text: 'new words' }, created_at: new Date().toISOString() })
    const post = s.fetchMock.getMockImplementation()!
    s.fetchMock.mockImplementation(async (u: string, init?: RequestInit) => (u.endsWith('/versions') ? new Response(JSON.stringify(s.rows), { status: 200, headers: { 'content-type': 'application/json' } }) : post(u, init)))
    recordEdit('00000000-0000-4000-8000-0000000000aa', 'old words', 'new words')
    const it = trayItems().find((x) => x.id.startsWith('nbe-'))!
    expect([it.state, it.you]).toEqual(['done', true])
    trayUndo(it)
    await settle(); await settle(); await settle()
    expect(s.rows.at(-1)!.content!.text).toBe('old words')
    expect(trayItems().find((x) => x.id === it.id)!.state).toBe('undone')
  })
})

describe('a Board lesson line goes to POST notebook/line (7.21)', () => {
  it('posts its source, skill and words to notebook/line, and counts as saved once the server files it', async () => {
    const calls: { url: string; body: Record<string, unknown> }[] = []
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      const body = init?.body ? JSON.parse(String(init.body)) : {}
      calls.push({ url, body })
      return new Response(JSON.stringify({ state: 'saved', block: { block_id: '00000000-0000-4000-8000-000000000001' } }), { status: 200, headers: { 'content-type': 'application/json' } })
    }))
    saveLessonLine('board-amortized', 'Pay a little more now so the rare big step is covered.', 'amortized_analysis')
    for (let i = 0; i < 5; i++) await settle()
    const line = calls.find((c) => c.url.endsWith('/notebook/line'))
    expect(line?.body).toMatchObject({ source_id: 'board-amortized', skill_id: 'amortized_analysis', text: 'Pay a little more now so the rare big step is covered.' })
    expect(isStored('board-amortized')).toBe(true)
  })
})
