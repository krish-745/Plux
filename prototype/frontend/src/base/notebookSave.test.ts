import { afterEach, describe, expect, it, vi } from 'vitest'
import { BOOKS, fileBook } from '@/riffs/notebook/v1/data'
import { resetNotebook, notebook, isUnsent } from '@/mvp/notebook'
import { kept, payload, saveToNotebook, type NbItem } from './notebookSave'

const item: NbItem = { source: 'today-q-q1', skill: 'Heaps', kind: 'question', author: 'verbatim', text: 'Where is the smallest key?', from: 'Today · a check on Heaps', extra: { yours: 'At a leaf', right: 'At the root' } }
const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })

afterEach(() => { vi.unstubAllGlobals(); kept.ids = {}; resetNotebook() })

describe('save to notebook', () => {
  it('builds the POST body with the source, skill and its book', () => {
    expect(payload(item)).toEqual({ kind: 'question', source_id: 'today-q-q1', skill_id: 'Heaps', author: 'verbatim', content: { kind: 'question', text: 'Where is the smallest key?', from: 'Today · a check on Heaps', home: 'ds', yours: 'At a leaf', right: 'At the root' } })
  })

  it('posts once; the same source twice keeps one block', async () => {
    const posts: unknown[] = []
    const stored: { source_id: string }[] = []
    vi.stubGlobal('fetch', vi.fn(async (_u: string, init?: RequestInit) => {
      if (init?.method === 'POST') { const b = JSON.parse(String(init.body)); posts.push(b); stored.push(b); return json({ ...b, block_id: 'x', version: 1, created_at: '' }) }
      return json(stored)
    }))
    expect(await saveToNotebook(item, { student: 'S1' })).toBe('saved')
    expect(await saveToNotebook(item, { student: 'S1' })).toBe('already')
    kept.ids = {} // a reload: the server's list says it is there
    expect(await saveToNotebook(item, { student: 'S1' })).toBe('already')
    expect(posts).toHaveLength(1)
  })

  it('sample data never posts, and a failed save is queued as Not saved yet, not marked saved', async () => {
    const f = vi.fn(async () => new Response('no', { status: 500 }))
    vi.stubGlobal('fetch', f)
    expect(await saveToNotebook(item, { sample: true })).toBe('sample')
    expect(f).not.toHaveBeenCalled()
    expect(await saveToNotebook(item, { student: 'S2' })).toBe('queued')
    expect(kept.ids['S2|today-q-q1']).toBeUndefined()
    expect(isUnsent('today-q-q1')).toBe(true)
    expect(notebook.blocks.find((b) => b.src === 'today-q-q1')?.sync).toBe('unsent')
  })

  it('files a live topic of its own under that skill, not Loose', () => {
    const b = { id: 'u', kind: 'text' as const, src: 's', skill: 'Hash maps', home: 'ds' as const, by: 'saved' as const, text: 't', from: 'f', at: 0 }
    const f = fileBook(BOOKS[0]!, [b], BOOKS)
    expect(f.sections.find((x) => x.skill === 'Hash maps')?.blocks).toHaveLength(1)
    expect(f.loose).toHaveLength(0)
  })
})
