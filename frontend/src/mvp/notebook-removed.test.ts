import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Row } from '@/riffs/notebook/v2/api'
import { isStored, mistakeFor, notebook, pullMistakes, resetNotebook, saveLine, saveItemMistake } from './notebook'
import { noteRemoval } from './notebook-edits'

/** A stand-in for the notebook route that keeps every version of a block and lists the latest of each. */
function server() {
  const all: Row[] = []
  const latest = () => [...new Map(all.map((r) => [r.block_id, r])).values()]
  vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) => {
    const json = (b: unknown) => new Response(JSON.stringify(b), { status: 200, headers: { 'content-type': 'application/json' } })
    if ((init?.method ?? 'GET') === 'GET') return json(latest())
    const b = JSON.parse(String(init!.body))
    const id = b.block_id ?? `00000000-0000-4000-8000-${String(all.length + 1).padStart(12, '0')}`
    const row: Row = { block_id: id, version: all.filter((r) => r.block_id === id).length + 1, kind: b.kind, source_id: b.source_id, skill_id: b.skill_id, author: b.author, content: b.content, created_at: new Date().toISOString() }
    all.push(row)
    return json(row)
  }))
  return all
}
const settle = () => new Promise((r) => setTimeout(r, 0))

beforeEach(() => resetNotebook())
afterEach(() => vi.unstubAllGlobals())

describe('a removed block is gone to everything that reads rows (T297/T298 integration)', () => {
  it('saving the same source again brings the block back as a new version, not a duplicate', async () => {
    const all = server()
    saveLine('board-r', 'Walk up from the new node.', 'AVL rotations')
    await settle(); await settle()
    const id = all[0]!.block_id
    all.push({ ...all[0]!, version: 2, content: { ...all[0]!.content, removed: true } }) // the Notebook removed it
    noteRemoval('board-r', true)
    expect(isStored('board-r')).toBe(false)
    expect(saveLine('board-r', 'Walk up from the new node.', 'AVL rotations')).toBe(true)
    await settle(); await settle(); await settle()
    expect(all.map((r) => [r.block_id, r.version, r.content!.removed === true])).toEqual([[id, 1, false], [id, 2, true], [id, 3, false]])
    expect(isStored('board-r')).toBe(true)
  })

  it('a removed mistake is not dealt as a reminder', async () => {
    const all = server()
    saveItemMistake({ item: 'i1', skill: 'Heaps', text: 'Build cost?', yours: 'O(n log n)', right: 'O(n)', options: ['O(n)', 'O(n log n)'] })
    await settle(); await settle()
    await pullMistakes('deck-1', true)
    expect(mistakeFor('Heaps')?.text).toBe('Build cost?')
    notebook.blocks = []
    all.push({ ...all[0]!, version: 2, content: { ...all[0]!.content, removed: true } })
    await pullMistakes('deck-2', true)
    expect(mistakeFor('Heaps')).toBeUndefined()
  })
})
