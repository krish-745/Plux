'use client'
/*
 * Studio: the chat parts (src/base/chat/parts), live, on sample data. Left, the chat sidebar with one of Plux's turns
 * (plan, what it read, cited words, files, a memory); ⌘K opens the palette inside it. Right, the parts around the
 * conversation (context and saved prompts on the composer, find, chats, memories). The pills switch each part's states.
 */
import { useEffect, useState } from 'react'
import { ComposerPrimitive } from '@assistant-ui/react'
import {
  ChatProvider,
  CitedText,
  CommandPalette,
  ContextChips,
  ContextMeter,
  DocRefs,
  FindBar,
  Marked,
  MemoryList,
  MemoryNote,
  PromptLibrary,
  RetrievalGroup,
  ToolRun,
  SAMPLE_CHUNKS,
  SAMPLE_CITED,
  SAMPLE_COMMANDS,
  SAMPLE_CONTEXT,
  SAMPLE_DOCS,
  SAMPLE_FIND,
  SAMPLE_MEMORIES,
  SAMPLE_NOW,
  SAMPLE_PROMPTS,
  SAMPLE_SOURCES,
  SAMPLE_THREADS,
  SAMPLE_TODOS,
  SourceList,
  ThreadList,
  TodoList,
  useCommandK,
  useFillComposer,
  useFind,
  type ContextItem,
  type RetrievalState,
  type Script,
  type ThreadInfo,
  type Todo
} from '@/base/chat'
import { toast } from '@/base/glass'
import { cx } from '@/base/cx'

const QUIET: Script = { open: [], reply: () => [{ say: 'Noted.' }] }

export default function ChatPartsLab() {
  return (
    <section className="ds-sec cht-parts-lab" data-testid="chat-parts-lab">
      <h2>Chat parts</h2>
      <p className="ds-note">
        The pieces inside and around a conversation with Plux, in the chat layer&rsquo;s look: margin notes with a hairline, quiet type, amber for what is lit. Left, the chat sidebar with one of Plux&rsquo;s turns; press ⌘K (Ctrl K)
        and the command palette opens inside it. Right, what sits around the thread. Sample data; the pills switch each part&rsquo;s states.
      </p>
      <div className="cht-parts-grid">
        <Turn />
        <div className="cht-parts-col">
          <ComposerPiece />
          <FindPiece />
          <ThreadsPiece />
          <MemoryPiece />
        </div>
      </div>
    </section>
  )
}

function States<T extends string>({ value, options, onChange }: { value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <div className="cht-parts-btns" role="group" aria-label="States">
      {options.map(([v, label]) => (
        <button key={v} type="button" className={cx('pill small', v === value ? 'picked' : 'ghosted')} aria-pressed={v === value} onClick={() => onChange(v)}>
          {label}
        </button>
      ))}
    </div>
  )
}

/** Plux's plan, run line by line: running, then done, a tick landing each time. */
function useTodoRun(run: number) {
  const [items, setItems] = useState<Todo[]>(SAMPLE_TODOS)
  useEffect(() => {
    let step = 0
    setItems(SAMPLE_TODOS)
    const t = window.setInterval(() => {
      step++
      const i = Math.floor((step - 1) / 2)
      const done = step % 2 === 0
      setItems(SAMPLE_TODOS.map((x, j) => ({ ...x, state: j < i || (j === i && done) ? 'done' : j === i ? 'running' : 'pending' })))
      if (step >= SAMPLE_TODOS.length * 2) window.clearInterval(t)
    }, 650)
    return () => window.clearInterval(t)
  }, [run])
  return items
}

function Turn() {
  const [run, setRun] = useState(0)
  const todos = useTodoRun(run)
  const [read, setRead] = useState<RetrievalState | 'empty'>('done')
  const [forgot, setForgot] = useState(false)
  const [palette, setPalette] = useState(false)
  useCommandK(setPalette)
  return (
    <div className="cht-parts-stage cht-pt" role="region" aria-label="Chat sidebar">
      <p className="cht-parts-ask">Why does warming a reaction speed it up, and what does a catalyst do?</p>
      <div className="cht-parts-turn">
        <TodoList items={todos} />
        <ToolRun names={['search_notes', 'show_cards', 'propose_change']} />
        <RetrievalGroup chunks={read === 'empty' ? [] : SAMPLE_CHUNKS} state={read === 'empty' ? 'done' : read} onRetry={() => setRead('done')} />
        <CitedText text={SAMPLE_CITED} sources={SAMPLE_SOURCES} />
        <SourceList sources={SAMPLE_SOURCES} />
        <DocRefs docs={SAMPLE_DOCS} onOpen={(d) => toast(`Opening ${d.name}`)} />
        <MemoryNote memory={SAMPLE_MEMORIES[0]!} forgotten={forgot} onForget={() => setForgot(true)} onUndo={() => setForgot(false)} />
      </div>
      <div className="cht-parts-piece">
        <States
          value={read}
          options={[
            ['done', 'Read'],
            ['reading', 'Reading'],
            ['empty', 'Found nothing'],
            ['error', 'Couldn’t read']
          ]}
          onChange={setRead}
        />
        <div className="cht-parts-btns">
          <button type="button" className="pill small ghosted" onClick={() => setRun((r) => r + 1)}>
            Run the plan again
          </button>
          <button type="button" className="pill small ghosted" onClick={() => setPalette(true)}>
            Commands ⌘K
          </button>
        </div>
      </div>
      <CommandPalette open={palette} onOpenChange={setPalette} groups={SAMPLE_COMMANDS} onRun={(c) => toast(c.label)} />
    </div>
  )
}

function ComposerPiece() {
  return (
    <div className="cht-parts-piece">
      <h3>Context and saved prompts</h3>
      <p>What Plux can see sits above the composer; take any of it away. A saved prompt fills the composer and never sends.</p>
      <ChatProvider script={QUIET}>
        <MiniComposer />
      </ChatProvider>
    </div>
  )
}

const ROOM: [string, number][] = [
  ['low', 18],
  ['mid', 58],
  ['high', 88]
]

function MiniComposer() {
  const [items, setItems] = useState<ContextItem[]>(SAMPLE_CONTEXT)
  const [removed, setRemoved] = useState<ContextItem[]>([])
  const [room, setRoom] = useState('mid')
  const fill = useFillComposer()
  return (
    <>
      <div className="cht-parts-dock cht-pt">
        <ContextChips
          items={items}
          removed={removed}
          onRemove={(c) => (setItems((x) => x.filter((i) => i.id !== c.id)), setRemoved((r) => [...r, c]))}
          onUndo={(c) => (setRemoved((r) => r.slice(0, -1)), setItems((x) => SAMPLE_CONTEXT.filter((i) => i.id === c.id || x.includes(i))))}
        />
        <ComposerPrimitive.Root className="cht-parts-compose" onSubmit={(e) => e.preventDefault()}>
          <ComposerPrimitive.Input className="cht-input-text" placeholder="Reply to Plux" rows={1} submitMode="none" aria-label="Message" />
        </ComposerPrimitive.Root>
        <div className="cht-parts-dock-bar">
          <PromptLibrary prompts={SAMPLE_PROMPTS} onPick={fill} />
          <ContextMeter used={ROOM.find((r) => r[0] === room)![1]} total={100} />
        </div>
      </div>
      <States
        value={room}
        options={[
          ['low', 'Plenty of room'],
          ['mid', 'Half used'],
          ['high', 'Nearly full']
        ]}
        onChange={setRoom}
      />
    </>
  )
}

function FindPiece() {
  const f = useFind(SAMPLE_FIND, 'rate')
  const [open, setOpen] = useState(true)
  const current = f.index >= 0 ? f.matches[f.index] : undefined
  return (
    <div className="cht-parts-piece">
      <h3>Find in this chat</h3>
      <p>Type to mark every match; Enter or the arrows step through them, Esc closes.</p>
      <div className="cht-parts-stage cht-pt">
        {open ? (
          <FindBar query={f.query} onQuery={f.setQuery} count={f.matches.length} index={f.index} onStep={f.step} onClose={() => setOpen(false)} />
        ) : (
          <div className="cht-parts-btns">
            <button type="button" className="pill small ghosted" onClick={() => setOpen(true)}>
              Find in chat
            </button>
          </div>
        )}
        <div className="cht-parts-convo" aria-label="Conversation">
          {SAMPLE_FIND.map((m) => (
            <p key={m.id} className={cx('cht-text', m.role === 'user' && 'is-user')}>
              <Marked msg={m} matches={open ? f.matches : []} current={open ? current : undefined} />
            </p>
          ))}
        </div>
      </div>
    </div>
  )
}

const BOARD_THREADS: ThreadInfo[] = [
  { id: 'bst', title: 'Search trees', last: 'Where does a new key go?', group: 'In your plan' },
  { id: 'rec', title: 'Recursion', last: 'What does factorial(4) return?', group: 'In your plan' },
  { id: 'metrics', title: 'Metrics', last: 'Where is the leak?', group: 'Other lessons' }
]

function ThreadsPiece() {
  const [threads, setThreads] = useState<ThreadInfo[]>(SAMPLE_THREADS)
  const [current, setCurrent] = useState('th1')
  const [mode, setMode] = useState<'list' | 'loading' | 'empty'>('list')
  const put = (id: string, archived: boolean) => setThreads((t) => t.map((x) => (x.id === id ? { ...x, archived } : x)))
  return (
    <div className="cht-parts-piece">
      <p>Each chat with its last line and when. Switch, start a new one, archive and bring back.</p>
      <ThreadList
        threads={mode === 'empty' ? [] : threads}
        loading={mode === 'loading'}
        current={current}
        now={SAMPLE_NOW}
        onSwitch={setCurrent}
        onNew={() => {
          const id = `th${Date.now()}`
          setThreads((t) => [{ id, title: 'New chat', last: 'Nothing said yet.', at: SAMPLE_NOW }, ...t])
          setCurrent(id)
        }}
        onArchive={(id) => put(id, true)}
        onUnarchive={(id) => put(id, false)}
      />
      <States
        value={mode}
        options={[
          ['list', 'Chats'],
          ['loading', 'Loading'],
          ['empty', 'None yet']
        ]}
        onChange={setMode}
      />
      <p>Grouped, as the Board's drawer: every board is a thread under a heading, with its own words and no archive.</p>
      <ThreadList
        threads={BOARD_THREADS}
        current="bst"
        now={SAMPLE_NOW}
        label="Boards"
        newLabel="New board"
        groups={['In your plan', 'Other lessons']}
        archivable={false}
        foot="Boards you start with your own question show up here."
      />
    </div>
  )
}

function MemoryPiece() {
  const [forgotten, setForgotten] = useState<string[]>([])
  const [mode, setMode] = useState<'list' | 'loading' | 'empty'>('list')
  return (
    <div className="cht-parts-piece">
      <MemoryList
        memories={mode === 'empty' ? [] : SAMPLE_MEMORIES}
        loading={mode === 'loading'}
        forgotten={forgotten}
        now={SAMPLE_NOW}
        onForget={(m) => setForgotten((f) => [...f, m.id])}
        onUndo={(m) => setForgotten((f) => f.filter((x) => x !== m.id))}
      />
      <States
        value={mode}
        options={[
          ['list', 'Memories'],
          ['loading', 'Loading'],
          ['empty', 'None yet']
        ]}
        onChange={setMode}
      />
    </div>
  )
}
