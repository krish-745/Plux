import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { notebook, resetNotebook, saveItemMistake, isStored } from '@/mvp/notebook'
import { DECK } from './data'
import { act, armReminders, dealt, today } from './state'

beforeEach(() => {
  resetNotebook()
  act.scenario('normal')
  vi.stubGlobal('fetch', vi.fn(async (_u: string, init?: RequestInit) => {
    const j = (b: unknown) => new Response(JSON.stringify(b), { status: 200, headers: { 'content-type': 'application/json' } })
    return init?.method === 'POST' ? j({ block_id: '00000000-0000-4000-8000-000000000001', version: 1, kind: 'question', source_id: 'x', skill_id: null, author: 'verbatim', content: {}, created_at: new Date().toISOString() }) : j([])
  }))
})
afterEach(() => vi.unstubAllGlobals())

describe('Today riff v2 and the Notebook (NB-04, NB-07)', () => {
  it('a wrong deck answer saves one question block; a right one saves nothing', async () => {
    const c = DECK[0]!
    act.answer(c, '6')
    expect(notebook.blocks.some((b) => b.src === `item-${c.id}`)).toBe(false)
    act.answer(c, '5')
    const b = notebook.blocks.find((x) => x.src === `item-${c.id}`)!
    expect([b.kind, b.yours, b.right, b.says]).toEqual(['question', '5', '6', '3 + 2 + 1 + 0 = 6.'])
    act.answer(c, '3')
    expect(notebook.blocks.filter((x) => x.src === `item-${c.id}`)).toHaveLength(1)
    await new Promise((r) => setTimeout(r, 0)); await new Promise((r) => setTimeout(r, 0))
    expect(isStored(`item-${c.id}`)).toBe(true)
  })

  it('"Don’t know" is not a mistake to save', () => {
    act.answer(DECK[0]!, 'Don’t know')
    expect(notebook.blocks.some((b) => b.src.startsWith('item-'))).toBe(false)
  })

  it('when a recall is due, the saved mistake comes first, then the fresh question (NB-07)', () => {
    const fresh = { ...DECK[0]!, id: 'dk-q2', skill: 'Hashing', live: undefined }
    saveItemMistake({ item: 'old', skill: 'Hashing', text: 'Load factor of 6 keys in 8 slots?', yours: '0.5', right: '0.75', options: ['0.5', '0.75', 'Don’t know'], says: '6 / 8.' })
    Object.assign(today, { live: { reached: true, deck: { cards: [fresh], answered: {}, day: 3 } } })
    armReminders(true)
    const ids = dealt(today).map((c) => c.id)
    expect(ids).toEqual(['rm-Hashing', 'dk-q2'])
    const rm = dealt(today)[0]!
    expect(rm.q).toMatchObject({ ask: 'Load factor of 6 keys in 8 slots?', right: '0.75', says: '6 / 8.' })
    // missing the reminder again saves nothing new
    act.answer(rm, '0.5')
    expect(notebook.blocks.filter((b) => b.src.startsWith('item-'))).toHaveLength(1)
    today.live = null
  })
})

describe('NB-07 across devices', () => {
  const stub = (rows: unknown[] | 'down') => vi.stubGlobal('fetch', vi.fn(async () => {
    if (rows === 'down') throw new TypeError('network')
    return new Response(JSON.stringify(rows), { status: 200, headers: { 'content-type': 'application/json' } })
  }))
  const row = { block_id: '00000000-0000-4000-8000-0000000000bb', version: 1, kind: 'question', source_id: 'item-far', skill_id: 'Hashing', author: 'verbatim', created_at: new Date().toISOString(), content: { text: 'Server question?', yours: 'a', right: 'b', options: ['a', 'b'], answer: 1, card: 'Hashing', solution: 'because' } }
  const live = () => Object.assign(today, { live: { reached: true, deck: { cards: [{ ...DECK[0]!, id: 'dk-z', skill: 'Hashing', live: undefined }], answered: {}, day: 9 }, todos: { cards: [], own: [] }, packs: { list: [] } } })

  it('a question saved on another device comes first, read once from the server', async () => {
    stub([row]); live()
    const { applyLive } = await import('./state')
    applyLive(today.live as never)
    await new Promise((r) => setTimeout(r, 5))
    expect(dealt(today).map((c) => c.id)).toEqual(['rm-Hashing', 'dk-z'])
    expect(dealt(today)[0]!.q).toMatchObject({ ask: 'Server question?', right: 'b', says: 'because' })
    today.live = null
  })

  it('offline, the local unsent mistake still answers; local wins over the server copy of the same source', async () => {
    stub('down'); live()
    saveItemMistake({ item: 'near', skill: 'Hashing', text: 'Local question?', yours: 'x', right: 'y', options: ['x', 'y'] })
    armReminders(true)
    expect(dealt(today)[0]!.q!.ask).toBe('Local question?')
    today.live = null
  })
})
