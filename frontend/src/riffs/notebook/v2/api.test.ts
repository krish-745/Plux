import { describe, expect, it } from 'vitest'
import { bringBackSave, editSave, fromRow, historyOf, isServerBlock, removeSave, toSave, whyNot, type Row } from './api'
import { ApiError } from '@/api/client'
import type { Blk } from './data'

const ID = '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f'
const row = (o: Partial<Row> = {}): Row => ({
  block_id: ID, version: 1, kind: 'own words', source_id: 'own-x', skill_id: 'Heaps', author: 'student',
  content: { kind: 'own', text: 'heapify goes bottom-up', from: 'Typed just now', home: 'ds' }, created_at: '2026-12-05T10:00:00Z', ...o,
})

describe('notebook adapters', () => {
  it('round-trips an own line', () => {
    const b = fromRow(row(), Date.parse('2026-12-05T10:30:00Z'))
    expect(b).toMatchObject({ id: ID, kind: 'own', src: 'own-x', skill: 'Heaps', home: 'ds', by: 'you', text: 'heapify goes bottom-up', at: 30 })
    expect(toSave(b)).toEqual({ block_id: ID, kind: 'own words', source_id: 'own-x', skill_id: 'Heaps', author: 'student', content: { kind: 'own', text: 'heapify goes bottom-up', from: 'Typed just now', home: 'ds' } })
  })

  it('files a side answer as a citation: there is no sixth kind (NB-10)', () => {
    const side: Blk = { id: 'in-5', kind: 'citation', src: 'btw-hash', skill: 'Hashing', home: 'ds', by: 'saved', text: 'Open addressing', from: '/btw', cite: 'cn-1', cites: ['cn-1', 'cn-2'], at: 0 }
    const s = toSave(side)
    expect(s).toMatchObject({ kind: 'citation', author: 'verbatim', content: { kind: 'citation', cites: ['cn-1', 'cn-2'] } })
    expect(s.block_id).toBeUndefined()
    expect(fromRow(row({ kind: s.kind, author: s.author, content: s.content }))).toMatchObject({ kind: 'citation', cites: ['cn-1', 'cn-2'] })
  })
  it('reads an old `side` row as a citation', () => {
    expect(fromRow(row({ kind: 'text', content: { kind: 'side', text: 'x', home: 'ds' } })).kind).toBe('citation')
  })

  it('a removal is a new version that keeps the words, and bringing back drops the flag', () => {
    const r = row({ block_id: ID, version: 2, kind: 'own words', author: 'student', content: { text: 'mine', home: 'ds', what: 'Added' } })
    const gone = removeSave(r, 'Removed “mine”')
    expect(gone).toMatchObject({ block_id: ID, kind: 'own words', author: 'student', content: { text: 'mine', removed: true, what: 'Removed “mine”' } })
    expect(fromRow(row({ ...gone, version: 3 })).removed).toBe(true)
    const back = bringBackSave(row({ ...gone, block_id: ID, version: 3, content: gone.content }), 'Brought back')
    expect(back.content).toEqual({ text: 'mine', home: 'ds', what: 'Brought back' })
    expect(fromRow(row({ ...back, version: 4 })).removed).toBeUndefined()
  })

  it('keeps a saved question’s worked solution and options', () => {
    const r = row({ kind: 'question', content: { kind: 'question', text: 'Q?', options: ['a', 'b'], answer: 1, solution: 'Because b.', home: 'ds' } })
    const b = fromRow(r)
    expect(b).toMatchObject({ kind: 'question', options: ['a', 'b'], answer: 1, solution: 'Because b.' })
    expect(toSave(b).content).toMatchObject({ solution: 'Because b.', options: ['a', 'b'] })
  })

  it('keeps a question’s fields', () => {
    const q: Blk = { id: 'x', kind: 'question', src: 'q', skill: null, home: 'os', by: 'saved', text: 'Q?', yours: 'a', right: 'b', options: ['a', 'b'], answer: 1, from: 'mock', at: 0 }
    const back = fromRow(row({ ...toSave(q), block_id: ID }))
    expect(back).toMatchObject({ kind: 'question', yours: 'a', right: 'b', options: ['a', 'b'], answer: 1, home: 'os', skill: null })
  })

  it('never throws on a row another screen saved', () => {
    const b = fromRow(row({ kind: 'scene', author: 'robot', source_id: null, content: {} }))
    expect(b).toMatchObject({ kind: 'scene', by: 'saved', text: '', src: ID, home: 'ds', from: 'Saved' })
    expect(fromRow(row({ content: null, created_at: 'garbage', kind: 'odd' })).kind).toBe('text')
    expect(fromRow(row({ content: { home: 'not-a-book' } })).home).toBe('ds')
  })

  it('reads a studio report card (a scene saved as {title, report})', () => {
    expect(fromRow(row({ kind: 'scene', author: 'verbatim', content: { title: 'Rate limiter', report: {} } })).text).toBe('Rate limiter')
  })

  it('an edit keeps everything the row held and changes only the words', () => {
    const upload = row({ kind: 'text', source_id: null, skill_id: null, content: { text: 'old', filename: 'n.txt', media_type: 'text/plain', data_base64: 'b2xk' } })
    expect(editSave(upload, 'new')).toEqual({
      block_id: ID, kind: 'text', source_id: null, skill_id: null, author: 'student',
      content: { text: 'new', filename: 'n.txt', media_type: 'text/plain', data_base64: 'b2xk' },
    })
  })

  it('tells server blocks from sample ones', () => {
    expect(isServerBlock({ id: ID })).toBe(true)
    for (const id of ['b1', 'in-2', 'own-3', 'notes-cn-11']) expect(isServerBlock({ id })).toBe(false)
  })

  it('numbers the history across blocks, newest first', () => {
    const a1 = row({ created_at: '2026-12-05T10:00:00Z' })
    const a2 = row({ version: 2, created_at: '2026-12-05T10:05:00Z', content: { kind: 'own', text: 'edited', home: 'ds' } })
    const b1 = row({ block_id: 'b', created_at: '2026-12-05T10:02:00Z', kind: 'text', author: 'verbatim', content: { text: 'saved', home: 'os' } })
    const h = historyOf([a1, b1, a2], Date.parse('2026-12-05T10:06:00Z'))
    expect(h.map((v) => [v.n, v.blk, v.book])).toEqual([[3, ID, 'ds'], [2, 'b', 'os'], [1, ID, 'ds']])
    expect(h[0]!.what).toContain('Edited')
    expect(h[1]!.who).toBe('saved')
  })

  it('reads rows the riffs-all page saved (content.ui, content.what) and uploads', () => {
    const theirs = row({ kind: 'text', content: { ui: 'side', text: 'open addressing', home: 'ds', what: 'Saved from /btw' } })
    expect(fromRow(theirs).kind).toBe('citation')
    expect(historyOf([theirs])[0]!.what).toBe('Saved from /btw')
    const up = row({ kind: 'text', source_id: 'upload:ab', content: { text: 'photo words', filename: 'p.png', media_type: 'image/png' } })
    expect(fromRow(up).from).toBe('Uploaded p.png')
  })

  it('an edit drops the old History label, so History calls it an edit', () => {
    const e = editSave(row({ content: { text: 'x', what: 'Saved from /btw', filename: 'n.txt' } }), 'y')
    expect(e.content).toEqual({ text: 'y', filename: 'n.txt' })
  })

  it('says why a write was refused', () => {
    expect(whyNot(new ApiError(404, '/x', '{"detail":"no such notebook block"}'))).toBe('Not saved (404): no such notebook block')
    expect(whyNot(new ApiError(422, '/x', '{"detail":[{"msg":"bad kind"}]}'))).toBe('Not saved (422): bad kind')
    expect(whyNot(new TypeError('fetch failed'))).toMatch(/didn’t answer/)
    expect(whyNot(new ApiError(404, '/x', '{"detail":"no such notebook block"}'), 'Not removed')).toBe('Not removed (404): no such notebook block')
  })
})
