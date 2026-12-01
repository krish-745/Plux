/*
 * Round 3 · Agent. One engine (fixtures/agent.ts), five ways to live with it. Every variant carries the whole inventory:
 * the dock everywhere (reads what's selected, `/` focuses it); intent routing (acting on the app → beside the page, talking
 * back → full attention); tool lines and sources; plan changes with Approve and Undo; lessons that open; cards; Talk with
 * the four-mood orb; /btw side questions with Keep as a note; quick capture with Undo; "not possible" with the nearest
 * option; plain mode, slow model and the daily cap; the guard for harassment and distress; Keep this for sensitive things;
 * Off the record and Pause memory, enforced; the changes tray with one badge; new chat and Esc; and a different behaviour
 * on the Board (agent-board.tsx). Switch Today / Board and the model states in the strip at the bottom left.
 */
import { useEffect, useRef, useState } from 'react'
import { D, Ico, Plux, TABS, type Screen } from '../kit'
import { TRIES, ask, getAgent, newChat, preview, setOffRecord, setSubject, show, useAgent, type TrayItem } from '../fixtures/agent'
import { DevStrip, Dock, Exchange, Notice, OffRecordBar, Orb, PrivacySwitches, Tray, TrayActions, TurnBody, useTalk, waitingCount } from './agent-parts'
import { Surface } from './agent-surface'
import { BoardAgent } from './agent-board'
import './agent.css'

const go = (p: TrayItem['link']) => show(p)
const lastTurnId = () => getAgent().turns.at(-1)?.id ?? null

/** The app's header: Plux's face (never the logo), the centred icon pill, and the three numbers. */
function AppTop() {
  return (
    <header className="ag3-top">
      <Plux size={30} />
      <nav className="tabs-pill">{TABS.map((t) => <button key={t} aria-label={t} data-on={t === 'Today' ? '' : undefined}><Ico /></button>)}</nav>
      <span className="row num" style={{ ['--g' as string]: '18px' }}><span className="stat">19d</span><span className="stat">{D.streak}</span><span className="stat">{D.points}</span></span>
    </header>
  )
}

/** Side questions live outside the thread: one card, the latest. */
function SideCard() {
  const s = useAgent()
  const t = [...s.turns].reverse().find((x) => x.lane === 'side')
  if (!t) return null
  return (
    <div className="ag3-sidecard">
      <span className="c">/btw {t.q}</span>
      <TurnBody t={t} go={go} />
    </div>
  )
}

function useEsc(f: () => void) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === 'Escape' && f()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  })
}

/** Just talk, full screen: a session with an opener, free turns and a close. Space or the orb, held, is the mic. */
function TalkFull({ onClose }: { onClose: () => void }) {
  const s = useAgent()
  const talk = useTalk((q) => ask(q))
  const [i, setI] = useState(0)
  const next = TRIES[i % TRIES.length]!
  const last = [...s.turns].reverse().find((t) => t.lane !== 'side')
  const say = () => (talk.up(next.q), setI(i + 1))
  useEsc(onClose)
  useEffect(() => {
    const d = (e: KeyboardEvent) => e.code === 'Space' && !e.repeat && (e.preventDefault(), talk.down())
    const u = (e: KeyboardEvent) => e.code === 'Space' && say()
    window.addEventListener('keydown', d)
    window.addEventListener('keyup', u)
    return () => (window.removeEventListener('keydown', d), window.removeEventListener('keyup', u))
  })
  return (
    <div className="ag3-talk">
      <div className="row between ag3-talk-top">
        <span className="c">Just talk</span>
        <div className="row" style={{ ['--g' as string]: '8px' }}><PrivacySwitches compact /><button className="btn sec sm" onClick={onClose}>End · Esc</button></div>
      </div>
      <OffRecordBar />
      <button className="ag3-talk-orb" onPointerDown={talk.down} onPointerUp={say} aria-label="Hold to talk"><Orb mood={talk.mood} size={220} /></button>
      <p className="ag3-caption">{talk.mood === 'listening' ? `“${next.q}”` : talk.caption || 'Hold the orb, or Space, and talk.'}</p>
      <span className="c">Next you’ll say “{next.label}”, to show {next.shows}</span>
      {last && talk.mood !== 'listening' && <div className="ag3-talk-made"><TurnBody t={last} go={go} /></div>}
    </div>
  )
}

/* ─── 1. Sidebar ─────────────────────────────────────────────────────────────── */
/* The shipped direction, finished. Acting on the app opens the left sidebar and Plux moves the page beside it; talking back
   takes the full screen, with "Move to sidebar". The Board gets no sidebar at all. */

function Sidebar() {
  const s = useAgent()
  const [mode, setMode] = useState<'none' | 'side' | 'full'>('none')
  const [tray, setTray] = useState(false)
  const [talk, setTalk] = useState(false)
  const [v, setV] = useState('')
  const log = useRef<HTMLOListElement>(null)
  useEsc(() => (tray ? setTray(false) : talk ? undefined : setMode('none')))
  useEffect(() => log.current?.lastElementChild?.scrollIntoView({ behavior: 'smooth', block: 'end' }), [s.turns.length, mode])
  if (s.where === 'board') return <><BoardAgent style="bubble" /><DevStrip /><Notice /></>

  const send = (q: string) => {
    const p = preview(q)
    ask(q)
    if (p && p.route !== 'Side lane') setMode(mode === 'side' || p.route === 'Sidebar' || p.route === 'Notebook' ? 'side' : 'full')
    setV('')
  }
  const thread = s.turns.filter((t) => t.lane !== 'side')
  const head = (full: boolean) => (
    <div className="ag3-head">
      <Plux size={26} /><b className="grow">Plux</b>
      <button className="ag3-ib" data-on={s.offRecord ? '' : undefined} aria-label={s.offRecord ? 'Off the record' : 'Go off the record'} title={s.offRecord ? 'Off the record' : 'Go off the record'} onClick={() => setOffRecord(!s.offRecord)}><Ico /></button>
      <button className="ag3-ib" aria-label="New chat" title="New chat" onClick={newChat} disabled={!s.turns.length}><Ico /></button>
      <button className="ag3-ib" aria-label={full ? 'Move to sidebar' : 'Full screen'} title={full ? 'Move to sidebar' : 'Full screen'} onClick={() => setMode(full ? 'side' : 'full')}><Ico /></button>
      <button className="ag3-ib" aria-label="Close, Esc" title="Close · Esc" onClick={() => setMode('none')}><Ico /></button>
    </div>
  )
  const compose = (
    <form className="ag3-compose" onSubmit={(e) => (e.preventDefault(), send(v))}>
      <input value={v} onChange={(e) => setV(e.target.value)} placeholder={s.offRecord ? 'Off the record · not kept' : 'Reply to Plux'} aria-label="Reply to Plux" />
      <button type="button" className="ag3-ib" aria-label="Talk" title="Talk" onClick={() => setTalk(true)}><Ico round /></button>
      <button className="ag3-send" aria-label="Send" disabled={!v.trim()}>↑</button>
    </form>
  )
  return (
    <div className="ag3-v1" data-mode={mode}>
      <aside className="ag3-v1-side" inert={mode !== 'side'} aria-label="Plux">
        {head(false)}
        <OffRecordBar />
        <ol className="ag3-log" ref={mode === 'side' ? log : undefined}>
          {!thread.length && <li className="c" style={{ padding: 16 }}>Ask about anything on the page. I’ll open the place and show you what I changed.</li>}
          {thread.map((t) => <Exchange key={t.id} t={t} go={go} />)}
        </ol>
        <SideCard />
        {mode === 'side' && compose}
      </aside>
      <div className="ag3-v1-panel">
        <AppTop />
        <Surface />
        {mode !== 'side' && (
          <div className="ag3-dockwrap">
            <SideCard />
            <Dock onSend={send} badge={waitingCount(s)} onTray={() => setTray(!tray)} />
          </div>
        )}
        {tray && <div className="ag3-pop"><Tray go={(p) => (setTray(false), go(p))} /><PrivacySwitches /></div>}
      </div>
      {mode === 'full' && (
        <div className="ag3-full">
          <div className="ag3-full-in">
            {head(true)}
            <OffRecordBar />
            <ol className="ag3-log big" ref={log}>{thread.map((t) => <Exchange key={t.id} t={t} go={(p) => (setMode('side'), go(p))} />)}</ol>
            <SideCard />
            {compose}
          </div>
        </div>
      )}
      {talk && <TalkFull onClose={() => setTalk(false)} />}
      <DevStrip />
      <Notice />
    </div>
  )
}

/* ─── 2. Receipts ────────────────────────────────────────────────────────────── */
/* Every turn leaves a receipt in the place it landed, including what was deliberately not kept. The ledger is the changes
   tray and the privacy proof in one column. Talking back widens the conversation over the page. */

function notKeptWhy(t: ReturnType<typeof getAgent>['turns'][number]): string {
  if (t.lane === 'offrecord') return 'Off the record · deleted when you go back on'
  const b = t.body
  if (b.k === 'tone') return 'A feeling for today · never stored'
  if (b.k === 'guard') return b.why === 'distress' ? 'Nothing from this is kept' : 'No memory written'
  if ((b.k === 'keep' || b.k === 'memo') && b.state === 'not') return 'You said not now · the draft is gone'
  if ((b.k === 'keep' || b.k === 'memo') && b.state === 'refused') return b.reason ?? ''
  return ''
}

function Receipts() {
  const s = useAgent()
  const [wide, setWide] = useState(false)
  const [mic, setMic] = useState(false)
  const talk = useTalk((q) => ask(q))
  if (s.where === 'board') return <><BoardAgent style="receipts" /><DevStrip /><Notice /></>
  const send = (q: string) => { const p = preview(q); ask(q); setWide(p?.route === 'Full screen') }
  const notKept = s.turns.filter((t) => notKeptWhy(t))
  const groups = (['Plan', 'Notebook', 'You', 'Today'] as const).map((l) => ({ name: l === 'You' ? 'You · What I keep' : l === 'Today' ? 'To-dos' : l, link: l, items: s.tray.filter((x) => x.link === l) }))
  return (
    <div className="ag3-v2" data-wide={wide ? '' : undefined}>
      <section className="ag3-v2-chat">
        <div className="ag3-head"><Plux size={26} /><b className="grow">Plux</b><button className="ag3-ib" aria-label="New chat" title="New chat" onClick={newChat}><Ico /></button>{wide && <button className="btn txt" onClick={() => setWide(false)}>Back to the page</button>}</div>
        <OffRecordBar />
        <ol className="ag3-log">
          {!s.turns.length && <li className="c" style={{ padding: 16 }}>What you ask lands somewhere. Each landing shows up on the right, with Undo.</li>}
          {s.turns.filter((t) => t.lane !== 'side').map((t) => <Exchange key={t.id} t={t} go={go} />)}
        </ol>
        <SideCard />
        {mic && (
          <div className="ag3-v2-mic" onPointerDown={talk.down} onPointerUp={() => talk.up()}>
            <Orb mood={talk.mood} size={84} />
            <span className="c grow">{talk.caption || 'Hold to talk'}</span>
            <button className="btn txt" onClick={() => setMic(false)}>Type instead</button>
          </div>
        )}
        <Dock onSend={send} lead={<button className="ag3-ib" aria-label="Talk" title="Talk" onClick={() => setMic(!mic)}><Ico round /></button>} placeholder="Ask, note, or /btw" />
      </section>
      <section className="ag3-v2-page">
        <AppTop />
        <Surface />
      </section>
      <aside className="ag3-v2-ledger">
        <div className="col" style={{ ['--g' as string]: '4px' }}>
          <b className="h3">Where things went</b>
          <span className="c">{waitingCount(s) ? `${waitingCount(s)} waiting for your yes` : 'Nothing waiting'}</span>
        </div>
        <PrivacySwitches />
        {groups.map((g) => g.items.length > 0 && (
          <div key={g.name} className="col" style={{ ['--g' as string]: '6px' }}>
            <button className="ag3-link" onClick={() => go(g.link)}>{g.name}</button>
            <ul className="col" style={{ ['--g' as string]: '6px' }}>
              {g.items.map((x) => (
                <li key={x.id} className="ag3-rcpt" data-state={x.state} data-fresh={x.fresh ? '' : undefined}>
                  <span className="s">{x.what}</span>
                  <span className="c">{x.state === 'undone' ? 'Undone' : x.why}</span>
                  <TrayActions item={x} go={go} />
                </li>
              ))}
            </ul>
          </div>
        ))}
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="c">Not kept</span>
          {!notKept.length && <span className="c faint">What Plux chose not to keep shows here, with why.</span>}
          {notKept.map((t) => (
            <div key={t.id} className="ag3-rcpt is-not">
              <span className="s">“{t.q}”</span>
              <span className="c">{notKeptWhy(t)}</span>
            </div>
          ))}
        </div>
      </aside>
      <DevStrip />
      <Notice />
    </div>
  )
}

/* ─── 3. Margin ──────────────────────────────────────────────────────────────── */
/* No chat column. Pick a thing on the page and ask: the answer is a note in the margin, pinned to that thing. Changes
   happen in place. A long answer opens as a reading view. On the Board, the margin is the board itself. */

function Margin() {
  const s = useAgent()
  const [read, setRead] = useState<string | null>(null)
  const [tab, setTab] = useState<'notes' | 'changes'>('notes')
  const [mic, setMic] = useState(false)
  const talk = useTalk((q) => ask(q))
  useEsc(() => setRead(null))
  if (s.where === 'board') return <><BoardAgent style="margin" /><DevStrip /><Notice /></>
  const notes = s.turns.filter((t) => t.lane !== 'side')
  const reading = s.turns.find((t) => t.id === read)
  const PICKS = ['Recursion card', 'Start · 10 min', 'Proofs this week']
  return (
    <div className="ag3-v3">
      <section className="ag3-v3-page">
        <AppTop />
        <Surface />
        <div className="ag3-v3-picks">
          <span className="c">Pick a thing, then ask about it</span>
          {PICKS.map((p) => <button key={p} className="chip" data-on={s.subject === p ? '' : undefined} onClick={() => setSubject(s.subject === p ? null : p)}>{p}</button>)}
        </div>
        <div className="ag3-dockwrap">
          <Dock onSend={(q) => ask(q)} placeholder={s.subject ? `Ask about ${s.subject}` : 'Ask me anything'} lead={<button className="ag3-ib" aria-label="Talk" title="Talk" onClick={() => setMic(!mic)}><Ico round /></button>} />
        </div>
      </section>
      <aside className="ag3-v3-margin">
        <div className="row between">
          <div className="ag3-seg" role="tablist">
            <button role="tab" data-on={tab === 'notes' ? '' : undefined} onClick={() => setTab('notes')}>Margin</button>
            <button role="tab" data-on={tab === 'changes' ? '' : undefined} onClick={() => setTab('changes')}>Changes{waitingCount(s) ? ` · ${waitingCount(s)}` : ''}</button>
          </div>
          <button className="btn txt" onClick={newChat} disabled={!s.turns.length}>Clear</button>
        </div>
        <PrivacySwitches compact />
        <OffRecordBar />
        {mic && <div className="ag3-v2-mic" onPointerDown={talk.down} onPointerUp={() => talk.up()}><Orb mood={talk.mood} size={72} /><span className="c grow">{talk.caption || 'Hold to talk'}</span></div>}
        {tab === 'changes' ? <Tray flat go={go} /> : (
          <ol className="ag3-v3-notes">
            {!notes.length && <li className="c">Notes from Plux pin here, next to what they’re about.</li>}
            {notes.map((t) => (
              <li key={t.id} className="ag3-mnote" data-lane={t.lane}>
                <span className="c">{t.about ? `Pinned to ${t.about}` : t.intent === 'app' ? `Changed on ${s.surface.place}` : 'On this page'}{t.lane === 'offrecord' ? ' · off the record' : ''}</span>
                <span className="s soft">{t.q}</span>
                <TurnBody t={t} go={go} />
                {(t.body.k === 'say' || t.body.k === 'cards') && <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => setRead(t.id)}>Read in full</button>}
              </li>
            ))}
          </ol>
        )}
        <SideCard />
      </aside>
      {reading && (
        <div className="ag3-full" onClick={() => setRead(null)}>
          <div className="ag3-full-in ag3-reading" onClick={(e) => e.stopPropagation()}>
            <div className="row between"><span className="c">{reading.about ? `About ${reading.about}` : 'Reading view'}</span><button className="btn sec sm" onClick={() => setRead(null)}>Back to the page · Esc</button></div>
            <h2 className="h1">{reading.q}</h2>
            <TurnBody t={reading} go={go} />
          </div>
        </div>
      )}
      <DevStrip />
      <Notice />
    </div>
  )
}

/* ─── 4. Talk ────────────────────────────────────────────────────────────────── */
/* Voice first. The orb is the dock; captions are the thread; what Plux makes rises above the captions as objects you can
   tap. Typing is one tap away. Off the record is a switch beside the orb. */

function TalkFirst() {
  const s = useAgent()
  const [type, setType] = useState(false)
  const [full, setFull] = useState(false)
  const [tray, setTray] = useState(false)
  const [i, setI] = useState(0)
  const talk = useTalk((q) => ask(q))
  const next = TRIES[i % TRIES.length]!
  if (s.where === 'board') return <><BoardAgent style="talk" /><DevStrip /><Notice /></>
  const made = s.turns.filter((t) => t.lane !== 'side').slice(-2)
  return (
    <div className="ag3-v4">
      <AppTop />
      <Surface />
      <div className="ag3-v4-made">
        {made.map((t) => <div key={t.id} className="ag3-v4-obj" data-lane={t.lane}><span className="c">You said “{t.q}”</span><TurnBody t={t} go={go} /></div>)}
        <SideCard />
      </div>
      {tray && <div className="ag3-pop ag3-v4-pop"><Tray go={(p) => (setTray(false), go(p))} /><PrivacySwitches /></div>}
      <div className="ag3-v4-dock">
        <OffRecordBar />
        <p className="ag3-caption sm">{talk.mood === 'listening' ? `“${next.q}”` : talk.caption || `Hold to talk. Next you’ll say “${next.label}”.`}</p>
        <div className="row" style={{ ['--g' as string]: '14px', justifyContent: 'center' }}>
          <button className="ag3-ib big" aria-label="What Plux changed today" title="What Plux changed today" onClick={() => setTray(!tray)}><Ico />{waitingCount(s) > 0 && <b className="num ag3-count">{waitingCount(s)}</b>}</button>
          <button className="ag3-ib big" data-on={s.offRecord ? '' : undefined} aria-label="Off the record" title={s.offRecord ? 'Back on the record' : 'Go off the record'} onClick={() => setOffRecord(!s.offRecord)}><Ico /></button>
          <button className="ag3-v4-orb" onPointerDown={talk.down} onPointerUp={() => (talk.up(next.q), setI(i + 1))} aria-label="Hold to talk"><Orb mood={talk.mood} size={88} /></button>
          <button className="ag3-ib big" aria-label="Type" title="Type" onClick={() => setType(!type)}><Ico /></button>
          <button className="ag3-ib big" aria-label="Just talk, full screen" title="Just talk, full screen" onClick={() => setFull(true)}><Ico round /></button>
        </div>
        {type && <Dock onSend={(q) => ask(q)} autoFocus placeholder="Type instead" chips={false} />}
        <div className="row wrap ag3-v4-say" style={{ ['--g' as string]: '6px' }}>
          {TRIES.map((x, k) => <button key={x.q} className="chip" data-on={k === i % TRIES.length ? '' : undefined} onClick={() => setI(k)}>{x.label}</button>)}
        </div>
      </div>
      {full && <TalkFull onClose={() => setFull(false)} />}
      <DevStrip />
      <Notice />
    </div>
  )
}

/* ─── 5. Palette ─────────────────────────────────────────────────────────────── */
/* `/` opens one box over the page. Modes are tokens (Ask, Side question, Note, Talk, Off the record), and before you
   send, a line says what will happen and what will be kept. Results come back in the box; "Put it on the page" moves Plux
   onto the surface. On the Board the same box opens scoped to the lesson. */

function Palette() {
  const s = useAgent()
  const [open, setOpen] = useState(false)
  const [mode, setMode] = useState<'ask' | 'btw' | 'note' | 'talk'>('ask')
  const [v, setV] = useState('')
  const [last, setLast] = useState<string | null>(null)
  const talk = useTalk((q) => { ask(q); setLast(lastTurnId()) })
  const ref = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (e.key === '/' && !/^(INPUT|TEXTAREA)$/.test(el.tagName)) { e.preventDefault(); setOpen(true) }
      if (e.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [])
  useEffect(() => { if (open) window.setTimeout(() => ref.current?.focus(), 40) }, [open, mode])
  const prefix = mode === 'btw' ? '/btw ' : mode === 'note' ? 'note: ' : ''
  const pv = preview(prefix + v)
  const result = s.turns.find((t) => t.id === last)
  const fire = (q: string) => { ask(q); setLast(lastTurnId()); setV('') }
  const board = s.where === 'board'
  const box = (close: () => void) => (
    <div className="ag3-pal-scrim" onClick={close}>
      <div className="ag3-pal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Ask Plux">
        <div className="row ag3-pal-modes" style={{ ['--g' as string]: '4px' }}>
          {([['ask', 'Ask'], ['btw', 'Side question'], ['note', 'Note'], ['talk', 'Talk']] as const).map(([m, w]) => <button key={m} className="chip" data-on={mode === m ? '' : undefined} onClick={() => setMode(m)}>{w}</button>)}
          <span className="grow" />
          <button className="chip line" data-on={s.offRecord ? '' : undefined} onClick={() => setOffRecord(!s.offRecord)}>{s.offRecord ? 'Off the record' : 'Go off the record'}</button>
        </div>
        {board && <span className="c">On the board · Search trees, step 3 · the lesson pauses while you ask</span>}
        {mode === 'talk' ? (
          <div className="ag3-pal-talk" onPointerDown={talk.down} onPointerUp={() => talk.up()}><Orb mood={talk.mood} size={110} /><span className="c">{talk.caption || 'Hold to talk'}</span></div>
        ) : (
          <form className="row ag3-pal-in" onSubmit={(e) => (e.preventDefault(), v.trim() && fire(prefix + v))}>
            {s.subject && <span className="tag">{s.subject}</span>}
            {prefix && <span className="tag">{prefix.trim()}</span>}
            <input ref={ref} value={v} onChange={(e) => setV(e.target.value)} placeholder={mode === 'note' ? 'What should go in your notebook?' : mode === 'btw' ? 'A quick question that stays out of this chat' : s.offRecord ? 'Off the record · not kept' : 'Ask, or tell Plux to do something'} aria-label="Ask Plux" />
            <span className="kbd">↵</span>
          </form>
        )}
        {pv && v && <div className="ag3-pal-pv"><span className="tag">{pv.route}</span><span className="s soft">{pv.line}</span></div>}
        <OffRecordBar />
        {result ? (
          <div className="ag3-pal-res">
            <span className="c">{result.q}</span>
            <TurnBody t={result} go={(p) => (go(p), close())} />
            <div className="row" style={{ ['--g' as string]: '6px' }}>
              {result.intent === 'app' && <button className="btn sec sm" onClick={close}>Put it on the page</button>}
              <button className="btn txt" onClick={() => setLast(null)}>Ask something else</button>
            </div>
          </div>
        ) : !v && (
          <div className="col" style={{ ['--g' as string]: '16px' }}>
            <div className="col" style={{ ['--g' as string]: '6px' }}>
              <span className="c">Try one</span>
              <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{TRIES.map((x) => <button key={x.q} className="chip" title={x.shows} onClick={() => fire(x.q)}>{x.label}</button>)}</div>
            </div>
            <Tray flat go={(p) => (go(p), close())} />
            <PrivacySwitches />
          </div>
        )}
      </div>
    </div>
  )
  if (board) return <><BoardAgent style="palette" input={(close) => box(close)} /><DevStrip /><Notice /></>
  return (
    <div className="ag3-v5">
      <AppTop />
      <Surface />
      <button className="ag3-v5-hint" onClick={() => setOpen(true)}>
        <Plux size={24} /><span className="grow">Ask me anything</span>{waitingCount(s) > 0 && <b className="num ag3-count static">{waitingCount(s)}</b>}<span className="kbd">/</span>
      </button>
      {open && box(() => setOpen(false))}
      <DevStrip />
      <Notice />
    </div>
  )
}

export const agent: Screen = {
  id: 'agent',
  label: 'Agent',
  tab: 'Today',
  variants: [
    { name: 'Sidebar', axis: 'acting on the app opens the left sidebar and moves the page; talking back takes the full screen', bare: true, render: () => <Sidebar /> },
    { name: 'Receipts', axis: 'every turn leaves a receipt where it landed, including what was deliberately not kept', bare: true, render: () => <Receipts /> },
    { name: 'Margin', axis: 'no chat column: answers pin to the thing you picked, changes happen in place', bare: true, render: () => <Margin /> },
    { name: 'Talk', axis: 'voice first: the orb is the dock, captions are the thread, objects rise above them', bare: true, render: () => <TalkFirst /> },
    { name: 'Palette', axis: '/ opens one box; it says what will happen and what will be kept before you send', bare: true, render: () => <Palette /> },
  ],
}
