import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { actOf, agent, ask, clearAgent, closeAgent, stopDeepen, stopTurn, turnsOfChat, undoTurn } from './agent'
import { dock, type Turn } from '@/mvp/dock'
import { find } from '@/mvp/log'
import { notebook } from '@/mvp/notebook'

/** The backend is unreachable: fetch fails like a dropped connection, so a turn falls back to the labelled sample. */
const offline = () => vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')))
const settled = (at: { offline?: boolean; t: { kind: string } }) => vi.waitFor(() => expect(at.offline).toBe(true))
const sse = (...events: object[]) => events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join('')
const reply = (body: string, status = 200) => vi.stubGlobal('fetch', vi.fn(async () => new Response(body, { status })))
afterEach(() => vi.unstubAllGlobals())

beforeEach(() => {
  offline()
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

  it('a capture files a note, acts on the notebook, and Undo takes the note back', async () => {
    const before = notebook.blocks.length
    const at = ask('add to my DS notebook: heaps keep the smallest on top')!
    await settled(at)
    expect(at.t.kind).toBe('captured')
    expect(at.act?.kind).toBe('file')
    expect(at.act?.href).toBe('notebook')
    expect(at.act?.needle).toContain('heaps keep')
    expect(notebook.blocks.length).toBe(before + 1)
    undoTurn(at.id)
    expect(notebook.blocks.length).toBe(before)
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('a move drafts a change on Today, and Undo withdraws it', async () => {
    const at = ask('move Databases to sem 6')!
    await settled(at)
    expect(at.act?.kind).toBe('draft')
    expect(at.act?.href).toBe('today')
    const id = at.t.kind === 'reply' && at.t.r.kind === 'change' ? at.t.r.change.id : ''
    expect(find(id)?.state).toBe('proposed')
    undoTurn(at.id)
    expect(find(id)?.state).toBe('undone')
  })

  it('Undo twice is harmless', async () => {
    const at = ask('note: hashing is O(1) on average')!
    await settled(at)
    undoTurn(at.id)
    undoTurn(at.id)
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('a blocked request, a capped day and plain words act on nothing', async () => {
    expect(actOf({ kind: 'capped', text: 'x' })).toBeNull()
    const blocked = ask('plan 30 credits this sem')!
    await settled(blocked)
    expect(blocked.act).toBeNull()
    dock.asked = dock.cap
    const capped = ask('what next?')!
    await settled(capped)
    expect(capped.t.kind).toBe('capped')
  })

  it('sends the place and the selected subject, and streams the reply with its sources', async () => {
    vi.stubGlobal('location', { hash: '#map' })
    const f = vi.fn(async () => new Response(sse({ type: 'tool', name: 'search_notes', result: {} }, { type: 'text', delta: 'Start with $x^2$. ' }, { type: 'show', kind: 'lesson', data: { card: 'c1', level: 1 } }, { type: 'done', turn_id: 't1', lane: 'main', cites: [], sources: [{ kind: 'note', label: 'Lecture 3' }], fallback: false })))
    vi.stubGlobal('fetch', f)
    const subject = { kind: 'card' as const, label: 'Recursion', id: 'recursion' }
    const at = ask('what is this?', subject)!
    await vi.waitFor(() => expect(at.seen).toBe(true))
    const body = JSON.parse((f.mock.calls[0] as unknown as [string, { body: string }])[1].body)
    expect(body.page).toEqual({ screen: 'plan', subject })
    expect(body.off_record).toBe(false)
    expect(at.t.kind === 'live' && at.t.state).toBe('done')
    expect(at.t.kind === 'live' && at.t.text).toBe('Start with $x^2$.')
    expect(at.t.kind === 'live' && at.t.tools).toEqual(['search_notes'])
    expect(at.t.kind === 'live' && at.t.shows[0]?.kind).toBe('lesson')
    expect(at.t.kind === 'live' && at.t.sources[0]?.label).toBe('Lecture 3')
    expect(at.offline).toBeUndefined()
    expect(agent.working).toBe(false)
  })

  it('a backend error is an error line, not a sample answer; 503 is offline', async () => {
    reply('nope', 500)
    const bad = ask('what next?')!
    await vi.waitFor(() => expect(bad.seen).toBe(true))
    expect(bad.t.kind === 'live' && bad.t.state).toBe('error')
    expect(bad.offline).toBeUndefined()
    reply('down', 503)
    const down = ask('what next now?')!
    await settled(down)
    expect(down.t.kind).not.toBe('live')
  })

  it('Stop aborts the request and keeps what had arrived', async () => {
    let signal: AbortSignal | undefined
    vi.stubGlobal('fetch', (_u: string, init: RequestInit) => ((signal = init.signal ?? undefined), new Promise(() => {})))
    const at = ask('what next?')!
    stopTurn(at.id)
    expect(signal?.aborted).toBe(true)
    expect(at.stopped).toBe(true)
  })

  describe('the deeper notes search (an answer that cited no note)', () => {
    const first = sse({ type: 'text', delta: 'Recursion is a function calling itself. ' }, { type: 'done', turn_id: 'first1', lane: 'main', cites: [], sources: [], fallback: false, thread_id: 'th1', deeper: true })
    const live = (at: { t: Turn }) => at.t as Extract<Turn, { kind: 'live' }>

    it('keeps the first answer, searches again with deeper_of, and swaps in a cited answer', async () => {
      const better = sse({ type: 'text', delta: 'Recursion solves a smaller copy of the problem [n1]. ' }, { type: 'done', turn_id: 'd1', lane: 'main', cites: ['n1'], sources: [{ kind: 'note', label: 'DSA notes' }], fallback: false, improved: true })
      const f = vi.fn().mockResolvedValueOnce(new Response(first)).mockResolvedValueOnce(new Response(better))
      vi.stubGlobal('fetch', f)
      const at = ask('explain recursion')!
      await vi.waitFor(() => expect(live(at).deepening).toBe('done'))
      const body = JSON.parse((f.mock.calls[1] as unknown as [string, { body: string }])[1].body)
      expect(body.deeper_of).toBe('first1')
      expect(body.thread_id).toBe('th1')
      expect(live(at).text).toBe('Recursion solves a smaller copy of the problem.')
      expect(live(at).sources[0]?.label).toBe('DSA notes')
    })

    it('nothing better keeps the first answer', async () => {
      const same = sse({ type: 'done', turn_id: 'd1', lane: 'main', cites: [], sources: [], fallback: false, improved: false })
      vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(new Response(first)).mockResolvedValueOnce(new Response(same)))
      const at = ask('explain recursion')!
      await vi.waitFor(() => expect(live(at).deepening).toBe('same'))
      expect(live(at).text).toBe('Recursion is a function calling itself.')
    })

    it('Stop searching aborts the deeper request and keeps the first answer', async () => {
      let signal: AbortSignal | undefined
      const f = vi.fn().mockResolvedValueOnce(new Response(first)).mockImplementationOnce((_u: string, init: RequestInit) => ((signal = init.signal ?? undefined), new Promise(() => {})))
      vi.stubGlobal('fetch', f)
      const at = ask('explain recursion')!
      await vi.waitFor(() => expect(live(at).deepening).toBe('run'))
      stopDeepen(at.id)
      expect(signal?.aborted).toBe(true)
      expect(live(at).deepening).toBe('stopped')
      expect(live(at).text).toBe('Recursion is a function calling itself.')
    })

    it('an answer that cited a note asks for nothing more', async () => {
      const cited = sse({ type: 'text', delta: 'A heap [n2]. ' }, { type: 'done', turn_id: 't9', lane: 'main', cites: ['n2'], sources: [{ kind: 'note', label: 'Heaps' }], fallback: false, deeper: false })
      const f = vi.fn(async () => new Response(cited))
      vi.stubGlobal('fetch', f)
      const at = ask('what is a heap')!
      await vi.waitFor(() => expect(at.seen).toBe(true))
      expect(f).toHaveBeenCalledTimes(1)
      expect(live(at).deepening).toBeUndefined()
    })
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

describe('the chat thread', () => {
  it('New chat closes the backend thread and forgets its id', () => {
    const calls: string[] = []
    vi.stubGlobal('fetch', async (u: string) => (calls.push(u), new Response('{"closed":true}', { status: 200 })))
    agent.threadId = 'th-1'
    clearAgent()
    expect(agent.threadId).toBeNull()
    expect(calls).toEqual(['/api/threads/th-1/close'])
    vi.unstubAllGlobals()
  })

  it('a stored chat comes back as finished turns, with the cites chat_store kept', () => {
    const turns = turnsOfChat([
      { id: 1, role: 'student', text: 'what is a heap?' },
      { id: 2, role: 'professor', text: 'A tree kept in order.', reply: JSON.stringify({ sources: [{ kind: 'note', label: 'DSA p.4' }] }) },
      { id: 3, role: 'student', text: 'left unanswered' }
    ])
    expect(turns).toHaveLength(1)
    expect(turns[0]!.q).toBe('what is a heap?')
    expect(turns[0]!.seen).toBe(true)
    const t = turns[0]!.t
    expect(t.kind === 'live' && t.text).toBe('A tree kept in order.')
    expect(t.kind === 'live' && t.sources[0]!.label).toBe('DSA p.4')
  })
})
