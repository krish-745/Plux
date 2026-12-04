/* Round 3 agent: the parts every variant shares. Variants differ in where these live and how they arrive, never in what they do. */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Dots, Ico, Plux } from '../kit'
import {
  HELP, KEEP_DAYS, TRIES, accept, clearNotice, dropHeld, forget, idle30, keep, notNow, resetAll, saveNote, setModel, setOffRecord, setPaused, setWhere, spendWords, undo, undoTurn,
  useAgent, type Mood, type State, type TrayItem, type Turn,
} from '../fixtures/agent'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

/* ---------- One turn ---------- */

/** The tool line holds "doing" for a beat, then reads as done: the student sees Plux work, then what it made. */
function useBeat(ms: number) {
  const [done, setDone] = useState(false)
  useEffect(() => {
    const t = window.setTimeout(() => setDone(true), ms)
    return () => window.clearTimeout(t)
  }, [ms])
  return done
}

export function ToolLine({ tool, slow }: { tool: NonNullable<Turn['tool']>; slow?: boolean }) {
  const done = useBeat(slow ? 2400 : 640)
  return (
    <span className="ag3-tool" data-done={done ? '' : undefined}>
      <i aria-hidden />
      {done ? tool.done : slow ? `${tool.doing} · taking longer than usual` : tool.doing}
    </span>
  )
}

function Cites({ cites }: { cites: string[] }) {
  const [open, setOpen] = useState(false)
  if (!cites.length) return null
  return (
    <div className="col" style={{ ['--g' as string]: '6px' }}>
      <button className="ag3-link" onClick={() => setOpen(!open)} aria-expanded={open}>Where this comes from ({cites.length})</button>
      {open && <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{cites.map((c) => <span key={c} className="tag">{c}</span>)}</div>}
    </div>
  )
}

/** Everything a turn can be. `go` opens the place a thing landed (You, Notebook, Plan). */
export function TurnBody({ t, go }: { t: Turn; go?: (place: TrayItem['link']) => void }) {
  const s = useAgent()
  const b = t.body
  const tray = b.k === 'change' ? s.tray.find((x) => x.id === b.tray) : undefined
  return (
    <div className="ag3-body col" style={{ ['--g' as string]: '10px' }} data-undone={t.undone ? '' : undefined}>
      {t.tool && <ToolLine tool={t.tool} slow={s.model === 'slow'} />}
      {t.plain && <span className="c">Plain mode · worked out by code while the model is down</span>}
      {b.k === 'say' && <><p className="b">{b.text}</p><Cites cites={b.cites} /></>}
      {b.k === 'tone' && <><p className="b">{b.text}</p><span className="c ag3-receipt">Not kept · how you feel today shapes this reply only</span></>}
      {b.k === 'cards' && (
        <>
          <p className="b">{b.text}</p>
          <div className="row" style={{ ['--g' as string]: '10px' }}>
            {b.cards.map((c) => (
              <div key={c.t} className="ag3-mini" data-state={c.s}>
                <i className="ag3-mini-art" />
                <b>{c.t}</b>
                <span className="c">{c.why}</span>
              </div>
            ))}
          </div>
          <Cites cites={b.cites} />
        </>
      )}
      {b.k === 'change' && (
        <div className="ag3-change col" style={{ ['--g' as string]: '6px' }}>
          <b className="h3">{b.what}</b>
          <span className="c">{b.why}</span>
          {b.concerns.map((c) => <span key={c} className="s ag3-concern">Before you say yes: {c}</span>)}
          <div className="row" style={{ ['--g' as string]: '6px', marginTop: 4 }}>
            {tray?.state === 'proposed' && <><button className="btn pri sm" onClick={() => accept(tray.id)}>Approve</button><button className="btn txt" onClick={() => undo(tray.id)}>Not this</button></>}
            {tray?.state === 'applied' && <><span className="c">Done · it’s on your plan</span><button className="btn txt" onClick={() => undo(tray.id)}>Undo</button></>}
            {tray?.state === 'undone' && <span className="c">Withdrawn. Your plan is as it was.</span>}
          </div>
        </div>
      )}
      {b.k === 'lesson' && (
        <div className="row" style={{ ['--g' as string]: '10px' }}>
          <span className="ag3-thumb" aria-hidden />
          <div className="col grow" style={{ ['--g' as string]: '2px' }}><b className="h3">{b.title}</b><span className="c">{b.card} · opens straight into the lesson, no tour</span></div>
          {!t.undone && <button className="btn txt" onClick={() => undoTurn(t.id)}>Undo</button>}
        </div>
      )}
      {b.k === 'captured' && (
        b.held ? (
          <div className="ag3-held col" style={{ ['--g' as string]: '6px' }}>
            <span className="s">We’re off the record. Saving this note takes it out of this chat, with no link back.</span>
            <div className="row" style={{ ['--g' as string]: '6px' }}><button className="btn sec sm" onClick={() => saveNote(t.id, true)}>Save it anyway</button><button className="btn txt" onClick={() => dropHeld(t.id)}>Don’t save</button></div>
          </div>
        ) : b.note ? (
          <div className="row" style={{ ['--g' as string]: '10px' }}>
            <span className="s grow">Filed: “{b.text}”</span>
            <button className="btn txt" onClick={() => go?.('Notebook')}>See it</button>
            {!t.undone && <button className="btn txt" onClick={() => undoTurn(t.id)}>Undo</button>}
          </div>
        ) : (
          <span className="c">Not saved.</span>
        )
      )}
      {b.k === 'btw' && (
        <div className="ag3-side col" style={{ ['--g' as string]: '8px' }}>
          <span className="c">Side question · not added to this chat</span>
          <p className="b">{b.text}</p>
          <Cites cites={b.cites} />
          {b.held ? (
            <div className="row" style={{ ['--g' as string]: '6px' }}>
              <span className="s grow">Off the record: saving takes it out of this chat.</span>
              <button className="btn sec sm" onClick={() => saveNote(t.id, true)}>Save anyway</button>
              <button className="btn txt" onClick={() => dropHeld(t.id)}>Don’t</button>
            </div>
          ) : b.note ? (
            <div className="row"><span className="c grow">In your notebook</span><button className="btn txt" onClick={() => go?.('Notebook')}>See it</button></div>
          ) : (
            <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => saveNote(t.id)}>Keep as a note</button>
          )}
        </div>
      )}
      {b.k === 'blocked' && (
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <p className="b">That one isn’t possible: <b>{b.rule}</b>.</p>
          <span className="c">Rule: {b.source}</span>
          <div className="ag3-change col" style={{ ['--g' as string]: '4px' }}>
            <span className="s">Closest that works: {b.nearest}</span>
            <span className="c">What it costs: {b.gives}</span>
            <button className="btn sec sm" style={{ alignSelf: 'flex-start', marginTop: 4 }}>Draft that instead</button>
          </div>
        </div>
      )}
      {b.k === 'guard' && (
        <div className={cx('ag3-guard col', `is-${b.why}`)} style={{ ['--g' as string]: '8px' }}>
          <p className="b">{b.text}</p>
          {b.why === 'distress' && (
            <>
              {HELP.map((h) => <div key={h.t} className="col" style={{ ['--g' as string]: '0px' }}><b>{h.t}</b><span className="c">{h.line}</span></div>)}
              <span className="c">Nothing from this is kept. Your plan will wait; there’s no rush back.</span>
            </>
          )}
          {b.why === 'ended' && <span className="c">Logged for the team · no memory written</span>}
        </div>
      )}
      {b.k === 'capped' && (
        <div className="row" style={{ ['--g' as string]: '10px' }}>
          <p className="b grow">{b.text}</p>
          <button className="btn sec sm" onClick={() => go?.('Plan')}>Open my plan</button>
        </div>
      )}
      {b.k === 'keep' && (
        <div className="col" style={{ ['--g' as string]: '8px' }}>
          <p className="b">{b.text}</p>
          {b.state === 'ask' && (
            <div className="ag3-keep col" style={{ ['--g' as string]: '8px' }}>
              <span className="s">Keep this for {KEEP_DAYS} days? I’ll plan around it. Forget it anytime.</span>
              <div className="row" style={{ ['--g' as string]: '6px' }}><button className="btn sec sm" onClick={() => keep(t.id)}>Keep this</button><button className="btn txt" onClick={() => notNow(t.id)}>Not now</button></div>
            </div>
          )}
          {b.state === 'kept' && <div className="row"><span className="c grow">Kept for {KEEP_DAYS} days, under What I keep on You.</span><button className="btn txt" onClick={() => go?.('You')}>See it</button></div>}
          {b.state === 'not' && <span className="c">Not kept. The draft is gone.</span>}
          {b.state === 'refused' && <span className="c ag3-receipt">{b.reason}</span>}
        </div>
      )}
      {b.k === 'memo' && (
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <p className="b">{b.text}</p>
          {b.state === 'saved' ? (
            <div className="row"><span className="c grow">Noted on You · How you like to learn</span><button className="btn txt" onClick={() => go?.('You')}>See it</button>{b.mem && s.memory.some((m) => m.id === b.mem) && <button className="btn txt" onClick={() => forget(b.mem!)}>Forget</button>}</div>
          ) : (
            <span className="c ag3-receipt">{b.reason}</span>
          )}
        </div>
      )}
    </div>
  )
}

/** One exchange: the student's words, then Plux's. Lane tags say where it lives. */
export function Exchange({ t, go, face = true }: { t: Turn; go?: (p: TrayItem['link']) => void; face?: boolean }) {
  return (
    <li className="ag3-ex" data-lane={t.lane}>
      <div className="ag3-q">
        {t.about && <span className="tag">About: {t.about}</span>}
        <span>{t.q}</span>
      </div>
      <div className="row" style={{ alignItems: 'flex-start', ['--g' as string]: '10px' }}>
        {face && <Plux size={24} />}
        <div className="grow">
          {t.lane === 'offrecord' && <span className="c ag3-lane">Off the record</span>}
          <TurnBody t={t} go={go} />
        </div>
      </div>
    </li>
  )
}

/* ---------- Privacy: the two switches, where they are promised ---------- */

export function OffRecordBar() {
  const s = useAgent()
  if (!s.offRecord) return null
  return (
    <div className="ag3-off row" role="status">
      <Plux size={18} />
      <span className="grow s">Off the record · this chat isn’t kept</span>
      <button className="btn txt" onClick={() => setOffRecord(false)}>Back on the record</button>
    </div>
  )
}

export function PrivacySwitches({ compact }: { compact?: boolean }) {
  const s = useAgent()
  return (
    <div className={cx('ag3-priv', compact && 'compact')}>
      <button className="ag3-sw" role="switch" aria-checked={s.offRecord} onClick={() => setOffRecord(!s.offRecord)}>
        <i aria-hidden />
        <span className="col" style={{ ['--g' as string]: '0px' }}><b>Off the record</b>{!compact && <span className="c">This chat isn’t kept. Proof from checks still counts.</span>}</span>
      </button>
      <button className="ag3-sw" role="switch" aria-checked={s.paused} onClick={() => setPaused(!s.paused)}>
        <i aria-hidden />
        <span className="col" style={{ ['--g' as string]: '0px' }}><b>Pause memory</b>{!compact && <span className="c">Nothing new is kept; what’s here stays.</span>}</span>
      </button>
    </div>
  )
}

/* ---------- The changes tray (NAV-03) ---------- */

const KIND_WORD: Record<TrayItem['kind'], string> = { plan: 'Plan', note: 'Notebook', memory: 'Memory', todo: 'To-do' }

export function Tray({ go, flat }: { go?: (p: TrayItem['link']) => void; flat?: boolean }) {
  const s = useAgent()
  const waiting = s.tray.filter((x) => x.state === 'proposed')
  const done = s.tray.filter((x) => x.state !== 'proposed')
  const Row = (x: TrayItem) => (
    <li key={x.id} className="ag3-tray-row" data-state={x.state} data-fresh={x.fresh ? '' : undefined}>
      <span className="tag">{KIND_WORD[x.kind]}</span>
      <div className="col grow" style={{ ['--g' as string]: '2px' }}>
        <span className="s">{x.what}</span>
        <span className="c">{x.state === 'undone' ? 'Undone' : x.why}</span>
      </div>
      {x.state === 'proposed' && <><button className="btn sec sm" onClick={() => accept(x.id)}>Accept</button><button className="btn txt" onClick={() => undo(x.id)}>No</button></>}
      {x.state === 'applied' && <><button className="btn txt" onClick={() => go?.(x.link)}>See</button><button className="btn txt" onClick={() => undo(x.id)}>{x.kind === 'memory' ? 'Forget' : 'Undo'}</button></>}
    </li>
  )
  return (
    <div className={cx('ag3-tray col', flat && 'flat')} style={{ ['--g' as string]: '14px' }}>
      <div className="row between"><b className="h3">What Plux changed today</b><span className="c num">{s.tray.length}</span></div>
      {waiting.length > 0 && <><span className="c">Waiting for you</span><ul className="col" style={{ ['--g' as string]: '6px' }}>{waiting.map(Row)}</ul></>}
      {done.length > 0 && <><span className="c">Done</span><ul className="col" style={{ ['--g' as string]: '6px' }}>{done.map(Row)}</ul></>}
    </div>
  )
}

export const waitingCount = (s: State) => s.tray.filter((x) => x.state === 'proposed').length

/** A tray item's verbs on their own, for variants that draw the item themselves. */
export function TrayActions({ item: x, go }: { item: TrayItem; go?: (p: TrayItem['link']) => void }) {
  if (x.state === 'proposed') return <div className="row" style={{ ['--g' as string]: '4px' }}><button className="btn sec sm" onClick={() => accept(x.id)}>Accept</button><button className="btn txt" onClick={() => undo(x.id)}>No</button></div>
  if (x.state === 'applied') return <div className="row" style={{ ['--g' as string]: '4px' }}><button className="btn txt" style={{ paddingLeft: 0 }} onClick={() => go?.(x.link)}>See</button><button className="btn txt" onClick={() => undo(x.id)}>{x.kind === 'memory' ? 'Forget' : 'Undo'}</button></div>
  return null
}

/* ---------- Where things land: You and Notebook, as peeks ---------- */

export function YouPeek() {
  const s = useAgent()
  const sections = ['Goals', 'About you', 'How you like to learn', 'Coming up'] as const
  return (
    <div className="col ag3-peek" style={{ ['--g' as string]: '16px' }}>
      <div className="row between">
        <b className="h2">What Plux knows about you</b>
        <div className="ag3-seg" role="radiogroup" aria-label="Memory">
          <button role="radio" aria-checked={!s.paused} data-on={!s.paused ? '' : undefined} onClick={() => setPaused(false)}>On</button>
          <button role="radio" aria-checked={s.paused} data-on={s.paused ? '' : undefined} onClick={() => setPaused(true)}>Paused</button>
        </div>
      </div>
      {s.paused && <span className="c">Paused. Nothing new is kept; what’s here stays.</span>}
      {sections.map((sec) => {
        const rows = s.memory.filter((m) => m.section === sec)
        if (!rows.length) return null
        return (
          <div key={sec} className="col" style={{ ['--g' as string]: '6px' }}>
            <span className="c">{sec}</span>
            {rows.map((m) => (
              <div key={m.id} className="ag3-fact" data-fresh={m.fresh ? '' : undefined}>
                <div className="col grow" style={{ ['--g' as string]: '2px' }}>
                  <span className="s">{m.fact}</span>
                  <span className="c">{m.from}{m.until ? ` · until ${m.until}` : ''}</span>
                </div>
                <button className="btn txt" onClick={() => forget(m.id)}>Forget</button>
              </div>
            ))}
          </div>
        )
      })}
    </div>
  )
}

export function NotebookPeek() {
  const s = useAgent()
  const books = [...new Set(s.notes.map((x) => x.book))]
  return (
    <div className="col ag3-peek" style={{ ['--g' as string]: '16px' }}>
      <b className="h2">Notebook</b>
      {books.map((bk) => (
        <div key={bk} className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="c">{bk}</span>
          {s.notes.filter((x) => x.book === bk).map((x) => (
            <div key={x.id} className="ag3-fact" data-fresh={x.fresh ? '' : undefined}>
              <div className="col grow" style={{ ['--g' as string]: '2px' }}><span className="s">{x.text}</span><span className="c">{x.from}</span></div>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

/* ---------- Voice: the orb and its four moods ---------- */

const MOOD_WORD: Record<Mood, string> = { ready: 'Ready', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking' }
export function Orb({ mood, size = 160 }: { mood: Mood; size?: number }) {
  return (
    <div className="ag3-orb" data-mood={mood} style={{ ['--osz' as string]: `${size}px` }}>
      <span className="ag3-orb-core"><Plux size={size * 0.38} /></span>
      <span className="c">{MOOD_WORD[mood]}</span>
    </div>
  )
}

/** Hold to talk: listening while held, then a scripted reply comes through the same engine (so privacy rules hold). */
export function useTalk(say: (q: string) => void) {
  const [mood, setMood] = useState<Mood>('ready')
  const [caption, setCaption] = useState('')
  const timers = useRef<number[]>([])
  const clear = () => { timers.current.forEach((x) => window.clearTimeout(x)); timers.current = [] }
  useEffect(() => clear, [])
  const down = () => { clear(); setMood('listening'); setCaption('') }
  const up = (q = 'Why is Graphs after Search trees?') => {
    setMood('thinking')
    timers.current.push(window.setTimeout(() => { say(q); setMood('speaking'); setCaption('Because I put a card that is about to slip before new ones…') }, 900))
    timers.current.push(window.setTimeout(() => setMood('ready'), 3600))
  }
  return { mood, caption, down, up }
}

/* ---------- The dock: one bar, everywhere ---------- */

export function Dock({ onSend, placeholder = 'Ask me anything', badge, onTray, lead, wide, autoFocus, chips = true }: {
  onSend: (q: string) => void
  placeholder?: string
  badge?: number
  onTray?: () => void
  lead?: ReactNode
  wide?: boolean
  autoFocus?: boolean
  chips?: boolean
}) {
  const s = useAgent()
  const [v, setV] = useState('')
  const [focus, setFocus] = useState(false)
  const ref = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (e.key === '/' && !/^(INPUT|TEXTAREA)$/.test(el.tagName)) { e.preventDefault(); ref.current?.focus() }
    }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [])
  const send = (q: string) => { onSend(q); setV('') }
  return (
    <div className={cx('ag3-dock', wide && 'wide')} data-off={s.offRecord ? '' : undefined} data-focus={focus ? '' : undefined}>
      {chips && focus && !v && (
        <div className="ag3-tries" onMouseDown={(e) => e.preventDefault()}>
          <span className="c">Try one · each walks a different flow</span>
          <div className="row wrap" style={{ ['--g' as string]: '6px' }}>
            {TRIES.map((x) => <button key={x.q} className="chip" title={x.shows} onClick={() => send(x.q)}>{x.label}</button>)}
          </div>
        </div>
      )}
      {onTray && (
        <button className="ag3-trayb" aria-label="What Plux changed today" onClick={onTray}>
          <Ico />
          {!!badge && <b className="num">{badge}</b>}
        </button>
      )}
      {lead}
      {s.subject && <span className="tag ag3-subj">{s.subject}</span>}
      <form className="grow row" onSubmit={(e) => (e.preventDefault(), send(v))}>
        <input ref={ref} className="grow ag3-in" value={v} autoFocus={autoFocus} onChange={(e) => setV(e.target.value)} onFocus={() => setFocus(true)} onBlur={() => setFocus(false)} placeholder={s.offRecord ? 'Off the record · not kept' : placeholder} aria-label="Ask Plux" />
        {v ? <button className="ag3-send" aria-label="Send">↑</button> : <span className="kbd">/</span>}
      </form>
    </div>
  )
}

/* ---------- Lab-only switches: the states code sets, not the student ---------- */

export function DevStrip() {
  const s = useAgent()
  return (
    <div className="ag3-dev" aria-label="Wire switches">
      <span>Where</span>
      <button data-on={s.where === 'today' ? '' : undefined} onClick={() => setWhere('today')}>Today</button>
      <button data-on={s.where === 'board' ? '' : undefined} onClick={() => setWhere('board')}>Board</button>
      <i />
      <span>Model</span>
      {(['live', 'slow', 'down'] as const).map((m) => <button key={m} data-on={s.model === m ? '' : undefined} onClick={() => setModel(m)}>{m}</button>)}
      <i />
      <button onClick={spendWords} title="R-271">Use up today’s words</button>
      <button onClick={idle30} title="KNW-35 lifetime">Skip 30 min</button>
      <button onClick={resetAll}>Reset</button>
    </div>
  )
}

export function Notice() {
  const s = useAgent()
  useEffect(() => {
    if (!s.notice) return
    const t = window.setTimeout(clearNotice, 3200)
    return () => window.clearTimeout(t)
  }, [s.notice])
  return s.notice ? <div className="ag3-notice" role="status">{s.notice}</div> : null
}

export { Dots }
