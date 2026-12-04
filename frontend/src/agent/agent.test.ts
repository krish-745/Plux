import { beforeEach, describe, expect, it } from 'vitest'
import { actOf, agent, ask, clearAgent, closeAgent, undoTurn } from './agent'
import { dock } from '@/mvp/dock'
import { find } from '@/mvp/log'
import { notebook } from '@/mvp/notebook'

beforeEach(() => {
  clearAgent()
  closeAgent()
  dock.asked = 0
  dock.subject = null
})

describe('the agent conversation', () => {
  it('a prompt opens the sidebar and appends a turn, many turns in order', () => {
    ask('what should I improve?')
    ask('why this order?')
    expect(agent.open).toBe(true)
    expect(agent.turns.map((t) => t.q)).toEqual(['what should I improve?', 'why this order?'])
    expect(new Set(agent.turns.map((t) => t.id)).size).toBe(2)
  })

  it('an empty prompt does nothing', () => {
    expect(ask('   ')).toBeNull()
    expect(agent.turns).toHaveLength(0)
    expect(agent.open).toBe(false)
  })

  it('a capture files a note, acts on the notebook, and Undo takes the note back', () => {
    const before = notebook.blocks.length
    const at = ask('add to my DS notebook: heaps keep the smallest on top')!
    expect(at.t.kind).toBe('captured')
    expect(at.act?.kind).toBe('file')
    expect(at.act?.href).toBe('notebook')
    expect(at.act?.needle).toContain('heaps keep')
    expect(notebook.blocks.length).toBe(before + 1)
    undoTurn(at.id)
    expect(notebook.blocks.length).toBe(before)
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('a move drafts a change on Today, and Undo withdraws it', () => {
    const at = ask('move Databases to sem 6')!
    expect(at.act?.kind).toBe('draft')
    expect(at.act?.href).toBe('today')
    const id = at.t.kind === 'reply' && at.t.r.kind === 'change' ? at.t.r.change.id : ''
    expect(find(id)?.state).toBe('proposed')
    undoTurn(at.id)
    expect(find(id)?.state).toBe('undone')
  })

  it('Undo twice is harmless', () => {
    const at = ask('note: hashing is O(1) on average')!
    undoTurn(at.id)
    undoTurn(at.id)
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('a blocked request, a capped day and plain words act on nothing', () => {
    expect(actOf({ kind: 'capped', text: 'x' })).toBeNull()
    expect(ask('plan 30 credits this sem')!.act).toBeNull()
    dock.asked = dock.cap
    expect(ask('what next?')!.t.kind).toBe('capped')
  })

  it('closing keeps the conversation; clearing starts over', () => {
    ask('what should I improve?')
    closeAgent()
    expect(agent.open).toBe(false)
    expect(agent.turns).toHaveLength(1)
    clearAgent()
    expect(agent.turns).toHaveLength(0)
  })
})

describe('what is selected', () => {
  it('"Why this order?" stays a plan question while a card is selected', async () => {
    const { aboutSubject } = await import('@/mvp/dock')
    expect(aboutSubject('Why this order?', { kind: 'card', label: 'Recursion', id: 'recursion' })).toBeNull()
  })
})
