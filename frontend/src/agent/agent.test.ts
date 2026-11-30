import { beforeEach, describe, expect, it } from 'vitest'
import { actOf, agent, ask, classifyIntent, clearAgent, closeAgent, expandToFullScreen, popToSidebar, undoTurn } from './agent'
import { dock, turn } from '@/mvp/dock'
import { find } from '@/mvp/log'
import { notebook } from '@/mvp/notebook'

beforeEach(() => {
  clearAgent()
  closeAgent()
  agent.fx.fullscreen = 0
  agent.fx.sidebar = 0
  dock.asked = 0
  dock.subject = null
})

describe('the agent conversation', () => {
  it('conversational prompts open full-screen chat with the entry beam/wave fx, and keep multi-turn order', () => {
    ask('what should I improve?', null, { from: 'dock' })
    expect(agent.fullscreen).toBe(true)
    expect(agent.open).toBe(false)
    expect(agent.fx.fullscreen).toBe(1)
    expect(agent.fx.sidebar).toBe(0)

    ask('why this order?', null, { from: 'fullscreen' })
    expect(agent.fullscreen).toBe(true)
    expect(agent.fx.fullscreen).toBe(1)
    expect(agent.turns.map((t) => t.q)).toEqual(['what should I improve?', 'why this order?'])
    expect(new Set(agent.turns.map((t) => t.id)).size).toBe(2)
  })

  it('app-action prompts go directly to the sidebar with the sidebar fx', () => {
    ask('open my plan', null, { from: 'dock' })
    expect(agent.open).toBe(true)
    expect(agent.fullscreen).toBe(false)
    expect(agent.fx.sidebar).toBe(1)
    expect(agent.turns[0]!.intent).toBe('app')
    expect(agent.turns[0]!.act?.href).toBe('map')
  })

  it('popping over from full screen to sidebar never fires the border beam fx', () => {
    ask('explain heaps', null, { from: 'dock' })
    expect(agent.fullscreen).toBe(true)
    expect(agent.fx.sidebar).toBe(0)

    popToSidebar()
    expect(agent.fullscreen).toBe(false)
    expect(agent.open).toBe(true)
    expect(agent.fx.sidebar).toBe(0)

    expandToFullScreen()
    expect(agent.fullscreen).toBe(true)
    expect(agent.open).toBe(false)
    expect(agent.fx.fullscreen).toBe(1)
  })

  it('classifies conversational Q&A vs section guiding and app edits accurately', () => {
    for (const q of ['explain heaps', 'what should I improve?', 'why this order?', 'am I on track?']) {
      const t = turn(q, null)
      expect(classifyIntent(q, t, actOf(t))).toBe('chat')
    }
    for (const q of ['open my plan', 'go to arena', 'open notebook', 'move Databases to sem 6', 'note: bfs uses a queue']) {
      const t = turn(q, null)
      expect(classifyIntent(q, t, actOf(t))).toBe('app')
    }
  })

  it('an empty prompt does nothing', () => {
    expect(ask('   ')).toBeNull()
    expect(agent.turns).toHaveLength(0)
    expect(agent.open).toBe(false)
    expect(agent.fullscreen).toBe(false)
  })

  it('a capture files a note, acts on the notebook, opens the sidebar, and Undo takes the note back', () => {
    const before = notebook.blocks.length
    const at = ask('add to my DS notebook: heaps keep the smallest on top')!
    expect(agent.open).toBe(true)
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
    expect(agent.open).toBe(true)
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

  it('a blocked request, a capped day and plain words act on nothing and stay in chat mode', () => {
    expect(actOf({ kind: 'capped', text: 'x' })).toBeNull()
    const blocked = ask('plan 30 credits this sem')!
    expect(blocked.act).toBeNull()
    expect(blocked.intent).toBe('chat')
    expect(agent.fullscreen).toBe(true)
    dock.asked = dock.cap
    expect(ask('what next?')!.t.kind).toBe('capped')
  })

  it('closing keeps the conversation; clearing starts over', () => {
    ask('what should I improve?')
    closeAgent()
    expect(agent.open).toBe(false)
    expect(agent.fullscreen).toBe(false)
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
