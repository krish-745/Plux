/**
 * Chat with the Professor: a multi-turn conversation with a test student. The Professor asks back for what a plan
 * needs (goal, programme, semesters finished), then plans; subject questions are answered from the notes. Every
 * turn is saved, and each reply opens to show what happened: what the message was read as, what was asked and why,
 * which courses counted as done, the engine's steps, the notes used and each model call.
 */
import { useEffect, useRef, useState } from 'react'
import { api, type ChatSlots, type ChatTraceStep, type ChatTurn, type Conversation, type ConversationRow } from './api'
import s from './admin-test.module.css'

const STARTERS = [
  'I need a plan to prepare for software roles and I have already cleared 5 semesters',
  'Make me a plan for AI engineer roles',
  'How does Dijkstra find shortest paths?'
]

const KIND_LABEL: Record<string, string> = {
  ask_back: 'Asked a question back',
  plan: 'Made a plan',
  answer: 'Answered from notes',
  other: 'Said what it can do',
  error: 'Something failed'
}

const SLOT_LABEL: Record<string, string> = { goal: 'Goal', programme: 'Programme', semesters_done: 'Semesters finished' }
const VALUE_LABEL: Record<string, string> = {
  software_engineer: 'Software engineer',
  ai_engineer: 'AI engineer',
  cse: 'CSE',
  aids: 'AI and data science'
}

function show(v: unknown): string {
  if (v == null) return '—'
  return VALUE_LABEL[String(v)] ?? String(v)
}

function Slots({ slots, asked }: { slots: ChatSlots; asked?: string | null }) {
  return (
    <dl className={s.stats}>
      {Object.entries(SLOT_LABEL).map(([k, label]) => (
        <div key={k}>
          <dt>{label}</dt>
          <dd className={asked === k ? s.worse : undefined}>
            {show((slots as Record<string, unknown>)[k])}
            {asked === k ? ' (asked)' : ''}
          </dd>
        </div>
      ))}
    </dl>
  )
}

function call(d: Record<string, unknown>) {
  const c = (d.call ?? d) as Record<string, unknown>
  if (!c.model) return null
  return (
    <span className={s.nodeMeta}>
      {String(c.model)} · {String(c.input_tokens ?? '?')} in / {String(c.output_tokens ?? '?')} out
      {c.cost_usd != null ? ` · $${Number(c.cost_usd).toFixed(6)}` : ''}
      {c.cached ? ' · from cache' : ''}
      {c.fake ? ' · fake' : ''}
      {c.error ? ` · ${String(c.error)}` : ''}
    </span>
  )
}

function list(v: unknown): string[] {
  return Array.isArray(v) ? (v as unknown[]).map(String) : []
}

function Step({ t }: { t: ChatTraceStep }) {
  const d = t.detail
  let body: React.ReactNode = null
  if (t.step === 'understand') {
    const read = (d.read ?? {}) as Record<string, unknown>
    const changed = (d.changed ?? {}) as Record<string, unknown>
    body = (
      <>
        <p>
          Read by <strong>{String(d.by)}</strong> as <span className={s.chip}>{String(d.intent)}</span>
          {Object.entries(read)
            .filter(([k, v]) => k !== 'intent' && v != null)
            .map(([k, v]) => (
              <span key={k} className={s.chip}>
                {SLOT_LABEL[k] ?? k}: {show(v)}
              </span>
            ))}
        </p>
        <p className={s.muted}>
          New or changed: {Object.keys(changed).length ? Object.entries(changed).map(([k, v]) => `${SLOT_LABEL[k] ?? k} → ${show(v)}`).join(', ') : 'nothing'}
        </p>
        <p>{call(d)}</p>
        <details>
          <summary>What the model was sent, and its reply</summary>
          <pre className={s.reply}>{JSON.stringify(d.sent, null, 2)}</pre>
          <pre className={s.reply}>{String(d.model_reply ?? '')}</pre>
        </details>
      </>
    )
  } else if (t.step === 'ask_back') {
    body = (
      <p className={s.muted}>
        Missing: {list(d.missing).map((k) => SLOT_LABEL[k] ?? k).join(', ')}. Asked for {SLOT_LABEL[String(d.asking_for)]} first. The
        question is written by code, not the model.
      </p>
    )
  } else if (t.step === 'mark_done') {
    body = (
      <details>
        <summary>
          {String(d.courses)} {show(d.programme)} courses from semesters 1–{String(d.semesters_done)} counted as finished
        </summary>
        <p className={s.muted}>{list(d.course_names).join(' · ')}</p>
      </details>
    )
  } else if (t.step === 'engine') {
    const j = (d.journey ?? {}) as Record<string, unknown>
    body = d.error ? (
      <p className={s.error}>{String(d.error)}</p>
    ) : (
      <>
        <p className={s.muted}>
          {String(d.goal)}: {String(j.topics)} topics in this programme · {String(d.claimed_topics)} from finished courses · ready{' '}
          {Math.round(Number(j.readiness_now ?? 0) * 100)}%
        </p>
        <ol className={s.notes}>
          {list(d.steps).map((x, i) => (
            <li key={i}>{x}</li>
          ))}
        </ol>
      </>
    )
  } else if (t.step === 'explain') {
    body = (
      <>
        <p>{call(d)}</p>
        <details>
          <summary>Facts the model was given</summary>
          <pre className={s.reply}>{JSON.stringify(d.sent, null, 2)}</pre>
        </details>
      </>
    )
  } else if (t.step === 'search') {
    body = (
      <p className={s.muted}>
        Searched for {list(d.words).join(', ') || 'nothing'}
        {list(d.dropped).length ? ` (left out: ${list(d.dropped).join(', ')})` : ''} · {String(d.candidates)} notes matched a word
      </p>
    )
  } else if (t.step === 'prompt') {
    body = <p className={s.muted}>Sent {list(d.notes_sent).join(', ') || 'no notes'}: notes only.</p>
  } else if (t.step === 'model') {
    body = <p>{call(d)}</p>
  } else if (t.step === 'check') {
    body = (
      <p className={s.muted}>
        Cited {list(d.cited).join(', ') || 'none'} · not cited {list(d.not_cited).join(', ') || 'none'}
        {list(d.unknown).length ? ` · cites unknown ${list(d.unknown).join(', ')}` : ''}
      </p>
    )
  }
  return (
    <li className={s.traceStep}>
      <div className={s.traceHead}>
        <strong>{t.label}</strong>
        <span className={s.nodeMeta}>{t.ms} ms</span>
      </div>
      {body}
    </li>
  )
}

function ProfessorTurn({ turn }: { turn: ChatTurn }) {
  const m = turn.meta
  const total = (m.trace ?? []).reduce((a, t) => a + (t.ms || 0), 0)
  return (
    <div className={s.bubbleProf}>
      <div className={s.bubbleHead}>
        <strong>Professor</strong>
        {m.kind && <span className={m.kind === 'ask_back' ? s.chipWarn : m.kind === 'error' ? s.chipBad : s.chipOk}>{KIND_LABEL[m.kind]}</span>}
        <span className={s.nodeMeta}>{Math.round(total)} ms</span>
      </div>
      <p className={s.bubbleText}>{turn.text}</p>
      {m.kind === 'plan' && m.plan && (
        <ol className={s.notes}>
          {m.plan.steps.map((st) => (
            <li key={st.n}>
              <strong>{st.kind === 'test_out' ? 'Prove it' : st.kind}</strong>: {st.topic?.name}
              <span className={s.nodeMeta}>
                {' '}
                · {st.course}
                {st.semester != null ? `, semester ${st.semester}` : ''} · {st.weight}
                {st.materials ? ` · ${st.materials.notes.length} notes, ${st.materials.questions.length} questions` : ''}
              </span>
            </li>
          ))}
        </ol>
      )}
      {m.kind === 'answer' && m.sources && m.sources.length > 0 && (
        <details>
          <summary>
            Sources ({m.citations?.cited.length ?? 0} of {m.sources.length} cited)
          </summary>
          {m.sources.map((n) => (
            <details key={n.id} className={s.source}>
              <summary>
                <span className={n.cited ? s.chipOk : s.chip}>{n.ref}</span> {n.name}
                <span className={s.nodeMeta}>{n.course ? ` · ${n.course}` : ''}</span>
              </summary>
              <pre className={s.reply}>{n.text}</pre>
            </details>
          ))}
        </details>
      )}
      {m.trace && m.trace.length > 0 && (
        <details>
          <summary>What happened ({m.trace.length} steps)</summary>
          <ol className={s.trace}>
            {m.trace.map((t, i) => (
              <Step key={i} t={t} />
            ))}
          </ol>
        </details>
      )}
    </div>
  )
}

export default function ChatPanel({ onCalled }: { onCalled?: () => void }) {
  const [rows, setRows] = useState<ConversationRow[]>([])
  const [conv, setConv] = useState<Conversation | null>(null)
  const [message, setMessage] = useState(STARTERS[0]!)
  const [fake, setFake] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const end = useRef<HTMLDivElement>(null)

  const refresh = () =>
    api
      .chats()
      .then((r) => setRows(r.conversations))
      .catch(() => {})

  useEffect(() => {
    void refresh()
  }, [])

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' })
  }, [conv?.turns.length])

  async function send(e?: React.FormEvent) {
    e?.preventDefault()
    const text = message.trim()
    if (!text) return
    setBusy(true)
    setError(null)
    try {
      const r = await api.chat({ conversation_id: conv?.id ?? null, message: text, fake, use_cache: true })
      setConv(r.conversation)
      setMessage('')
      onCalled?.()
      void refresh()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function open(id: number) {
    try {
      setConv((await api.chatGet(id)).conversation)
      setError(null)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  function startNew() {
    setConv(null)
    setMessage(STARTERS[0]!)
    setError(null)
  }

  return (
    <section className={s.panel} aria-labelledby="chat-h">
      <div className={s.panelHead}>
        <h2 id="chat-h">Chat with the Professor</h2>
        <p className={s.muted}>
          A conversation with a test student. It asks back for what a plan needs, then plans; subject questions are
          answered from the notes. Open any reply to see what happened.
        </p>
      </div>

      <div className={s.chatLayout}>
        <aside className={s.chatList}>
          <button className={s.secondary} onClick={startNew}>
            New conversation
          </button>
          <ul className={s.nodeList}>
            {rows.map((r) => (
              <li key={r.id} className={s.nodeItem}>
                <button className={s.linkBtn} onClick={() => void open(r.id)}>
                  #{r.id} {r.first ? r.first.slice(0, 48) : '(empty)'}
                  {r.first && r.first.length > 48 ? '…' : ''}
                </button>
                <span className={s.nodeMeta}>
                  {r.turns} turns{conv?.id === r.id ? ' · open' : ''}
                </span>
              </li>
            ))}
            {rows.length === 0 && <li className={s.muted}>No conversations yet.</li>}
          </ul>
        </aside>

        <div className={s.chatMain}>
          <div className={s.knows}>
            <span className={s.nodeMeta}>
              {conv ? `Conversation #${conv.id} · what the Professor knows so far` : 'New conversation · nothing known yet'}
            </span>
            <Slots slots={conv?.state.slots ?? {}} asked={conv?.state.asked} />
          </div>

          <div className={s.transcript}>
            {(conv?.turns ?? []).map((t) =>
              t.role === 'student' ? (
                <div key={t.id} className={s.bubbleStudent}>
                  <div className={s.bubbleHead}>
                    <strong>Student</strong>
                    <span className={s.nodeMeta}>{new Date(t.created_at).toLocaleTimeString()}</span>
                  </div>
                  <p className={s.bubbleText}>{t.text}</p>
                </div>
              ) : (
                <ProfessorTurn key={t.id} turn={t} />
              )
            )}
            {!conv && <p className={s.muted}>Type a message below, or pick a starter.</p>}
            <div ref={end} />
          </div>

          {error && <p className={s.error}>{error}</p>}

          <form className={s.composer} onSubmit={send}>
            {!conv && (
              <div className={s.chips}>
                {STARTERS.map((q) => (
                  <button key={q} type="button" className={s.secondary} onClick={() => setMessage(q)}>
                    {q}
                  </button>
                ))}
              </div>
            )}
            <textarea
              rows={2}
              value={message}
              placeholder="Write as the student…"
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  void send()
                }
              }}
            />
            <div className={s.actions}>
              <button className={s.primary} disabled={busy || !message.trim()}>
                {busy ? 'Thinking…' : 'Send'}
              </button>
              <label className={s.check}>
                <input type="checkbox" checked={fake} onChange={(e) => setFake(e.target.checked)} />
                Fake model (free; keyword rules read the message)
              </label>
            </div>
          </form>
        </div>
      </div>
    </section>
  )
}
