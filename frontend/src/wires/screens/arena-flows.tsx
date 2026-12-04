/*
 * Arena round 3: the playable flows every variant opens. Each one ends in a Result built by code from the fixtures,
 * saved to the shared store (arena-store.ts) so it shows in Past results and survives reload.
 *   mock      M4 timed mock, or a past paper's format (EXM-03)     practice  M3 with the free hint ladder (R-034)
 *   interview M5–M8 call: hold to talk, cut in, reflex lane, 3 gradings   sprint  M21 80 in 8 with the ghost (R-159)
 *   market    M20 market-making on three dice                       customer  M17 script fix + hidden-fact customer
 *   sheet/canvas/pad  Studio M16, M12, M7 with code checks          quant     R-363 learn → practise → Quant mock
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { In, Plux } from '../kit'
import {
  ASKS, BETTER, CRITERIA, DICE, FACTS, GRADING, INKS, MOCK, PAPER, QUANT, REFLEX, ROOMS, SCRIPT_LINES, TURNS,
  agreed, fairAfter, fills, ghostLine, marketReport, resultLine, sheetTruth, sprintItems, sprintScore,
  type Check, type Q, type Quote, type Result,
} from '../fixtures/arena'
import { addResult, getArena, logTry, saveToNotebook, setGhost, setQuant, useArena } from './arena-store'

export type Done = (r: Result) => void
const clock = (s: number) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.max(0, s) % 60).padStart(2, '0')}`

/** Counts down once started; `run` false pauses */
export function useCountdown(secs: number, run = true) {
  const [left, setLeft] = useState(secs)
  useEffect(() => {
    if (!run) return
    const t = window.setInterval(() => setLeft((l) => Math.max(0, l - 1)), 1000)
    return () => window.clearInterval(t)
  }, [run])
  return left
}

/** The room's bar: leave on the left, the room in the middle, live meters on the right */
export function RoomBar({ title, onLeave, leave = 'Leave', children }: { title: string; onLeave: () => void; leave?: string; children?: ReactNode }) {
  return (
    <div className="ar3-bar">
      <button className="btn txt" onClick={onLeave}>← {leave}</button>
      <span className="h3 grow" style={{ textAlign: 'center' }}>{title}</span>
      <span className="row" style={{ ['--g' as string]: '10px' }}>{children}</span>
    </div>
  )
}

const Opt = ({ on, right, wrong, children, onClick }: { on?: boolean; right?: boolean; wrong?: boolean; children: ReactNode; onClick?: () => void }) => (
  <button className="ar3-opt" data-on={on ? '' : undefined} data-right={right ? '' : undefined} data-wrong={wrong ? '' : undefined} onClick={onClick}>{children}</button>
)

/* ═════════════════ M4 timed mock ═════════════════ */
export function MockFlow({ roomId = 'oa', qs, onDone, onLeave }: { roomId?: string; qs?: Q[]; onDone: Done; onLeave: () => void }) {
  const room = ROOMS[roomId]!
  const set = qs ?? (roomId === 'osmid' ? PAPER : MOCK)
  const [phase, setPhase] = useState<'brief' | 'live'>('brief')
  const [at, setAt] = useState(0)
  const [ans, setAns] = useState<Record<string, number>>({})
  const [flag, setFlag] = useState<string[]>([])
  const left = useCountdown(room.mins * 60, phase === 'live')
  const submit = () => {
    const wrong = set.filter((q) => ans[q.id] !== q.right)
    const right = set.length - wrong.length
    const keep = set.filter((q) => wrong.includes(q) || flag.includes(q.id))
    const sprint = right / set.length < 0.6 ? wrong[0]?.skill : null
    onDone(addResult({
      room: roomId, flow: 'mock', title: room.title, status: 'Counts as proof',
      headline: right === set.length ? `All ${set.length}. First try.` : `${right} of ${set.length}. ${keep.length ? `${keep.length} to keep.` : ''}`,
      checks: set.map((q, i) => ({ id: q.id, label: q.skill, pass: ans[q.id] === q.right, where: `Q${i + 1}`, note: ans[q.id] == null ? 'Blank counts as wrong' : q.source })),
      next: sprint ? `Under 60%: a 4-day sprint on ${sprint} is offered for your plan.` : 'Keep what went wrong, then take the next mock before the real date.',
      changed: [
        ...set.filter((q) => ans[q.id] === q.right).map((q) => `${q.skill}: proof added (marked by code)`),
        ...(sprint ? [`Sprint on ${sprint} offered for Plan (4 days)`] : []),
      ],
      moments: set.map((q, i) => ({ at: (i + 0.5) / set.length, label: `Q${i + 1} ${q.skill}`, ok: ans[q.id] === q.right, detail: `${q.options[q.right]}. ${q.why}` })),
      saveable: keep.map((q) => ({ id: q.id, t: q.q, fix: `${q.options[q.right]}. ${q.why}` })),
    }))
  }
  if (phase === 'brief')
    return (
      <div className="ar3-room">
        <RoomBar title={room.title} onLeave={onLeave} />
        <In className="ar3-brief">
          <h1 className="h1">{room.title}</h1>
          <div className="row" style={{ ['--g' as string]: '28px' }}>
            <span><b className="d2 num">{set.length}</b> <span className="c">questions</span></span>
            <span><b className="d2 num">{room.mins}</b> <span className="c">minutes</span></span>
            <span><b className="d2">Off</b> <span className="c">notebook and hints</span></span>
          </div>
          <p className="b soft">Marked by code. Flag anything you’re unsure of; after you submit, only wrong and flagged answers can be saved. Never during.</p>
          <button className="btn pri lg" onClick={() => setPhase('live')}>Start · the clock runs</button>
        </In>
      </div>
    )
  const q = set[at]!
  return (
    <div className="ar3-room">
      <RoomBar title={room.title} onLeave={onLeave} leave="Quit">
        <span className="tag">Notebook closed</span><span className="ar3-timer num">{clock(left)}</span>
      </RoomBar>
      <div className="ar3-mock">
        <nav className="ar3-qnav" aria-label="Questions">
          {set.map((x, i) => <button key={x.id} data-on={i === at ? '' : undefined} data-done={ans[x.id] != null ? '' : undefined} data-flag={flag.includes(x.id) ? '' : undefined} onClick={() => setAt(i)}>{i + 1}</button>)}
        </nav>
        <In key={q.id} className="col" style={{ ['--g' as string]: '18px' }}>
          <span className="c">{q.skill} · {q.source}</span>
          <h2 className="h1" style={{ maxWidth: 760 }}>{q.q}</h2>
          <div className="ar3-opts">{q.options.map((o, i) => <Opt key={o} on={ans[q.id] === i} onClick={() => setAns({ ...ans, [q.id]: i })}>{o}</Opt>)}</div>
          <div className="row">
            <button className="btn sec sm" onClick={() => setFlag((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))}>{flag.includes(q.id) ? 'Unflag' : 'Flag to save after'}</button>
            <span className="grow" />
            {at < set.length - 1 ? <button className="btn sec" onClick={() => setAt(at + 1)}>Next</button> : <button className="btn pri" onClick={submit}>Submit {Object.keys(ans).length}/{set.length}</button>}
          </div>
        </In>
      </div>
    </div>
  )
}

/* ═════════════════ M3 practice with the free hint ladder ═════════════════ */
const RUNGS = ['Nudge', 'Worked step', 'Just show me'] as const
export function PracticeFlow({ qs = MOCK.filter((q) => q.hints), title = 'Practice: trees', roomId = 'trees', onDone, onLeave, embedded }: { qs?: Q[]; title?: string; roomId?: string; onDone: Done; onLeave: () => void; embedded?: boolean }) {
  const [at, setAt] = useState(0)
  const [rung, setRung] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  const [log, setLog] = useState<{ ok: boolean; hints: number; shown: boolean }[]>([])
  const q = qs[at]!
  const shown = rung >= 3
  const answered = pick != null || shown
  const ok = pick === q.right && !shown
  const next = () => {
    const entry = { ok, hints: rung, shown }
    logTry(ok, rung)
    const all = [...log, entry]
    setLog(all)
    if (at < qs.length - 1) { setAt(at + 1); setRung(0); setPick(null); return }
    const alone = all.filter((x) => x.ok && !x.hints).length
    onDone(addResult({
      room: roomId, flow: 'practice', title, status: 'Practised', headline: `${alone} of ${all.length} alone. Hints cost nothing.`,
      checks: qs.map((x, i) => ({ id: x.id, label: x.skill, pass: all[i]!.ok, where: `Q${i + 1}`, note: all[i]!.shown ? 'Shown, not counted' : all[i]!.hints ? `With ${all[i]!.hints} hint${all[i]!.hints > 1 ? 's' : ''}` : 'Alone' })),
      next: 'Try the timed mock when you can do these without a nudge.', changed: ['Solo rate updated from this log (R-127)', ...(all.some((x) => x.shown) ? ['Shown answers don’t count toward any card'] : [])],
      moments: qs.map((x, i) => ({ at: (i + 0.5) / qs.length, label: x.skill, ok: all[i]!.ok })),
    }))
  }
  const body = (
    <div className="ar3-practice">
      <In key={q.id} className="col" style={{ ['--g' as string]: '18px' }}>
        <span className="c">Question {at + 1} of {qs.length} · {q.source}</span>
        <h2 className="h1" style={{ maxWidth: 680 }}>{q.q}</h2>
        <div className="ar3-opts">
          {q.options.map((o, i) => <Opt key={o} on={pick === i} right={answered && i === q.right} wrong={pick === i && i !== q.right} onClick={() => !answered && setPick(i)}>{o}</Opt>)}
        </div>
        {answered && (
          <In className="card tight" style={{ maxWidth: 680 }}>
            <b>{shown ? 'Shown, not counted.' : ok ? (rung ? `Right, with ${rung} hint${rung > 1 ? 's' : ''}.` : 'Right, alone.') : 'Not this one.'}</b> <span className="soft">{q.why}</span>
          </In>
        )}
        {answered && <button className="btn pri" style={{ alignSelf: 'flex-start' }} onClick={next}>{at < qs.length - 1 ? 'Next question' : 'Finish'}</button>}
      </In>
      <aside className="ar3-hints">
        <span className="h3">Stuck?</span>
        {RUNGS.map((h, i) => (
          <button key={h} className="ar3-rung" data-on={rung > i ? '' : undefined} disabled={answered || rung !== i} onClick={() => setRung(i + 1)}>
            <b>{h}</b>
            {rung > i && <span className="s soft">{i < 2 ? q.hints?.[i] ?? 'No hint written for this item yet.' : `${q.options[q.right]}. ${q.why}`}</span>}
          </button>
        ))}
        <span className="c">Each rung is one tap and costs nothing. “Just show me” means this one isn’t counted.</span>
      </aside>
    </div>
  )
  if (embedded) return body
  return <div className="ar3-room"><RoomBar title={title} onLeave={onLeave} />{body}</div>
}

/* ═════════════════ M5 interview as a call ═════════════════ */
type Line = { who: 'them' | 'you' | 'reflex'; text: string; cut?: boolean }
export function InterviewFlow({ roomId = 'tech', onDone, onLeave, board }: { roomId?: string; onDone: Done; onLeave: () => void; board?: boolean }) {
  const room = ROOMS[roomId]!
  const [phase, setPhase] = useState<'ready' | 'live' | 'grading'>('ready')
  const [step, setStep] = useState(0)
  const [lines, setLines] = useState<Line[]>([])
  const [talk, setTalk] = useState<'idle' | 'them' | 'you'>('idle')
  const [mode, setMode] = useState<'voice' | 'text'>('voice')
  const [draft, setDraft] = useState('')
  const [g, setG] = useState(0)
  const [pins, setPins] = useState<string[]>([])
  const left = useCountdown(room.mins * 60, phase === 'live')
  const used = lines.filter((l) => l.who === 'you').length
  const ended = step >= TURNS.length - 1 && talk === 'idle'
  const say = (i: number) => { setTalk('them'); setLines((l) => [...l, { who: 'them', text: TURNS[i]!.them }]); window.setTimeout(() => setTalk((t) => (t === 'them' ? 'idle' : t)), 1600) }
  const begin = () => { setPhase('live'); say(0) }
  const reply = (text: string) => {
    setLines((l) => {
      const copy = [...l]
      // Cutting in (VOX-03) keeps only what was heard of their line
      if (talk === 'them') { const last = copy[copy.length - 1]!; copy[copy.length - 1] = { ...last, text: `${last.text.slice(0, Math.ceil(last.text.length * 0.55))}…`, cut: true } }
      return [...copy, { who: 'you', text }, { who: 'reflex', text: REFLEX[step % REFLEX.length]! }]
    })
    setTalk('idle')
    if (board) setPins((p) => [...p, ['Per-key limit', 'Token bucket in Redis', 'Bucket vs window', 'Fail open + local count'][step] ?? 'Note'])
    const n = step + 1
    setStep(n)
    window.setTimeout(() => say(n), 700)
  }
  const press = () => { if (!ended && TURNS[step]?.you) setTalk('you') }
  const release = () => { if (talk === 'you') reply(TURNS[step]!.you) }
  useEffect(() => {
    if (phase !== 'live') return
    const down = (e: KeyboardEvent) => { if (e.code === 'Space' && !(e.target instanceof HTMLInputElement) && !e.repeat) { e.preventDefault(); press() } }
    const up = (e: KeyboardEvent) => { if (e.code === 'Space' && !(e.target instanceof HTMLInputElement)) release() }
    addEventListener('keydown', down); addEventListener('keyup', up)
    return () => { removeEventListener('keydown', down); removeEventListener('keyup', up) }
  })
  const grade = () => {
    setPhase('grading')
    let i = 0
    const t = window.setInterval(() => {
      i++; setG(i)
      if (i >= GRADING.length) {
        window.clearInterval(t)
        const counted = CRITERIA.filter((c) => agreed(c.grades))
        onDone(addResult({
          room: roomId, flow: 'interview', title: `${room.title}: rate limiter`, status: roomId === 'pitch' ? 'Practised' : 'Practice score, capped',
          headline: `Solid on ${counted.filter((c) => Math.round(c.grades.reduce((a, b) => a + b) / 3) >= 3).length} of ${CRITERIA.length}. ${CRITERIA.find((c) => agreed(c.grades) && c.grades[0]! < 3)?.name ?? 'Edge cases'} is the one to fix.`,
          rubric: CRITERIA,
          checks: CRITERIA.map((c, k) => ({ id: `c${k}`, label: c.name, pass: agreed(c.grades) && Math.round(c.grades.reduce((a, b) => a + b) / 3) >= 3, where: `Turn ${c.at + 1}`, note: agreed(c.grades) ? `Graded ${c.grades.join(', ')}` : 'Graders split, not counted' })),
          next: 'Redo turn 3: say what each option costs.', changed: ['Interviews count as practice until graders agree with people', 'Trade-offs offered for Thursday (fixture)'],
          moments: CRITERIA.map((c) => ({ at: (c.at + 0.5) / 4, label: c.name, ok: agreed(c.grades) && c.grades[0]! >= 3, detail: BETTER[c.at] ?? c.why })),
          extra: { turns: used },
        }))
      }
    }, 450)
  }
  const tail = useRef<HTMLDivElement>(null)
  useEffect(() => { tail.current?.scrollTo({ top: 1e6, behavior: 'smooth' }) }, [lines.length])

  if (phase === 'ready')
    return (
      <div className="ar3-room">
        <RoomBar title={room.title} onLeave={onLeave} />
        <In className="ar3-brief" style={{ alignItems: 'center', textAlign: 'center' }}>
          <Plux size={96} />
          <p className="h2" style={{ maxWidth: 520 }}>“I’ll step out of being Plux and play {room.who.toLowerCase()} for {room.mins} minutes. I’ll be back after.”</p>
          <p className="b soft" style={{ maxWidth: 520 }}>{room.brief}</p>
          <div className="row" style={{ ['--g' as string]: '6px' }}>{room.chips.map((c) => <span key={c} className="chip">{c}</span>)}</div>
          <button className="btn pri lg" onClick={begin}>I’m ready</button>
          <span className="c">Hold the button or Space to talk. You can type instead at any point.</span>
        </In>
      </div>
    )
  if (phase === 'grading')
    return (
      <div className="ar3-room">
        <RoomBar title={room.title} onLeave={onLeave} leave="Arena" />
        <div className="ar3-brief" style={{ alignItems: 'center' }}>
          <Plux size={72} />
          <ol className="col" style={{ ['--g' as string]: '10px' }}>
            {GRADING.map((s, i) => <li key={s} className="row s" style={{ opacity: i <= g ? 1 : 0.35 }}><i className="ar3-tick" data-on={i < g ? '' : undefined} />{s}</li>)}
          </ol>
          <span className="c">Three gradings; a score counts only where they agree.</span>
        </div>
      </div>
    )
  return (
    <div className="ar3-room" data-board={board ? '' : undefined}>
      <RoomBar title={room.title} onLeave={onLeave} leave="Quit">
        <span className="c num">{used}/12 turns</span><span className="ar3-timer num">{clock(left)}</span>
      </RoomBar>
      <div className={board ? 'ar3-callboard' : 'ar3-call'}>
        {board && (
          <div className="ar3-board">
            <span className="c">Shared board · Plux pins what you said; drag to arrange (wireframe)</span>
            <div className="ar3-board-canvas">
              {['Client', 'API gateway', ...pins].map((p, i) => <In key={p + i} i={i} className="ar3-box" style={{ left: 40 + (i % 3) * 210, top: 40 + Math.floor(i / 3) * 120 }}>{p}</In>)}
            </div>
          </div>
        )}
        <div className="ar3-tiles">
          <div className="ar3-tile them" data-talk={talk === 'them' ? '' : undefined}><Plux size={board ? 56 : 120} /><span className="s">{room.title.split(':')[0]} · played by Plux</span></div>
          <div className="ar3-tile you" data-talk={talk === 'you' ? '' : undefined}><span className="ar3-you">You</span><span className="s">{talk === 'you' ? 'Listening…' : mode === 'voice' ? 'Mic ready' : 'Typing'}</span></div>
        </div>
        <div className="ar3-captions" ref={tail}>
          {lines.map((l, i) => <p key={i} className={`ar3-cap ${l.who}`}>{l.who === 'them' ? <b>{room.title.split(':')[0]}: </b> : l.who === 'you' ? <b>You: </b> : null}{l.text}{l.cut && <span className="tag" style={{ marginLeft: 8 }}>You cut in</span>}</p>)}
        </div>
      </div>
      <div className="ar3-talkbar">
        {mode === 'voice' ? (
          <button className="ar3-hold" data-on={talk === 'you' ? '' : undefined} disabled={ended} onPointerDown={press} onPointerUp={release} onPointerLeave={release}>
            {ended ? 'Round over' : talk === 'you' ? 'Release to send' : talk === 'them' ? 'Hold to cut in' : 'Hold to talk · Space'}
          </button>
        ) : (
          <form className="row grow" onSubmit={(e) => { e.preventDefault(); if (draft.trim() && !ended) { reply(draft.trim()); setDraft('') } }}>
            <input className="ar3-input grow" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Type your answer" />
            <button className="btn sec" disabled={!draft.trim() || ended}>Send</button>
          </form>
        )}
        <button className="btn txt" onClick={() => setMode(mode === 'voice' ? 'text' : 'voice')}>{mode === 'voice' ? 'Type instead' : 'Talk instead'}</button>
        <button className="btn sec" disabled={!used} onClick={grade}>End and grade</button>
      </div>
    </div>
  )
}

/* ═════════════════ M21 mental maths sprint ═════════════════ */
export function SprintFlow({ n = 80, secs = 480, onDone, onLeave, embedded, onEmbeddedDone }: { n?: number; secs?: number; onDone: Done; onLeave: () => void; embedded?: boolean; onEmbeddedDone?: (s: { score: number; reached: number }) => void }) {
  const { ghost } = useArena()
  const items = useMemo(() => sprintItems(7, n), [n])
  const [phase, setPhase] = useState<'brief' | 'live'>('brief')
  const [picks, setPicks] = useState<(number | null)[]>(() => Array(n).fill(null))
  const [at, setAt] = useState(0)
  const left = useCountdown(secs, phase === 'live')
  const finish = () => {
    const s = sprintScore(items, picks)
    if (onEmbeddedDone) return onEmbeddedDone(s)
    const best = getArena().ghost
    setGhost(s.score)
    onDone(addResult({
      room: 'sprint', flow: 'sprint', title: 'Mental maths sprint', status: 'Counts as proof', headline: `${s.reached} reached, score ${s.score}. ${ghostLine(s.score, best)}`,
      checks: [{ id: 'acc', label: 'Right on 9 in 10 you answered', pass: s.reached > 0 && s.right / s.reached >= 0.9, where: 'Score', note: s.reached ? `${Math.round((s.right / s.reached) * 100)}%` : 'None answered' }, { id: 'pace', label: `Reached half the set (${Math.ceil(n / 2)})`, pass: s.reached >= n / 2, where: 'Score', note: `${s.reached} reached` }],
      next: 'Your ghost is now the run to beat next time.', changed: [best == null || s.score > best ? `Ghost set to ${s.score}` : `Ghost stays at ${best}`, 'Arithmetic speed: a new data point'],
      moments: Array.from({ length: Math.ceil(n / 10) }, (_, k) => ({ at: (k + 0.5) / Math.ceil(n / 10), label: `Items ${k * 10 + 1}–${Math.min(n, k * 10 + 10)}`, ok: picks.slice(k * 10, k * 10 + 10).filter((p, j) => p === items[k * 10 + j]!.right).length >= 7 })),
      extra: { score: s.score, best: best ?? s.score, line: resultLine(items, picks) },
    }))
  }
  useEffect(() => { if (phase === 'live' && (left === 0 || at >= n)) finish() }, [left, at]) // eslint-disable-line react-hooks/exhaustive-deps
  const wrap = (c: ReactNode) => (embedded ? c : <div className="ar3-room"><RoomBar title="Mental maths sprint" onLeave={onLeave} leave="Leave the studio">{phase === 'live' && <span className="ar3-timer num">{clock(left)}</span>}</RoomBar>{c}</div>)
  if (phase === 'brief')
    return wrap(
      <In className="ar3-brief">
        <h1 className="h1">{n} in {Math.round(secs / 60)} minute{secs > 60 ? 's' : ''}</h1>
        <p className="b soft">Four options each. No going back. +1 right, −1 wrong, blanks are 0. Your ghost is your own best run{ghost != null ? ` (${ghost})` : ''}; you see the comparison after, never during, so it can’t rush you.</p>
        <button className="btn pri lg" style={{ alignSelf: 'flex-start' }} onClick={() => setPhase('live')}>Go</button>
      </In>,
    )
  const it = items[Math.min(at, n - 1)]!
  const s = sprintScore(items, picks)
  return wrap(
    <div className="ar3-sprint">
      {embedded && <span className="ar3-timer num" style={{ alignSelf: 'center' }}>{clock(left)}</span>}
      <span className="c num">{at + 1} / {n} · score {s.score}</span>
      <In key={at} className="d1 num">{it.a} {it.op} {it.b}</In>
      <div className="ar3-opts four">{it.options.map((o, i) => <Opt key={i} onClick={() => { setPicks((p) => p.map((x, j) => (j === at ? i : x))); setAt(at + 1) }}>{o}</Opt>)}</div>
      <div className="row"><button className="btn txt" onClick={() => setAt(at + 1)}>Skip (0)</button><button className="btn txt" onClick={finish}>End now</button></div>
      <div className="ar3-strip">{items.map((x, i) => <i key={i} data-s={picks[i] == null ? (i < at ? 'skip' : '') : picks[i] === x.right ? 'ok' : 'no'} />)}</div>
    </div>,
  )
}

/* ═════════════════ M20 market-making ═════════════════ */
export function MarketFlow({ onDone, onLeave, embedded, onEmbeddedDone }: { onDone: Done; onLeave: () => void; embedded?: boolean; onEmbeddedDone?: (pnl: number, checks: Check[]) => void }) {
  const [round, setRound] = useState(0)
  const [quotes, setQuotes] = useState<Quote[]>([])
  const [q, setQ] = useState<Quote>({ bid: 9, ask: 12 })
  const done = quotes.length === 4
  const shown = DICE.slice(0, Math.min(round, 3))
  const f = fills(quotes)
  const inv = f.reduce((s, x) => s + (x.side === 'you bought' ? 1 : -1), 0)
  const settle = () => {
    const rep = marketReport(quotes)
    if (onEmbeddedDone) return onEmbeddedDone(rep.pnl, rep.checks)
    onDone(addResult({
      room: 'market', flow: 'market', title: 'Market-making: three dice', status: 'Fixture', headline: `P&L ${rep.pnl >= 0 ? '+' : ''}${rep.pnl.toFixed(1)} against a fair-value quoter’s ${rep.refPnl >= 0 ? '+' : ''}${rep.refPnl.toFixed(1)}.`,
      checks: rep.checks, next: rep.checks.find((c) => !c.pass)?.label ? `Next run: ${rep.checks.find((c) => !c.pass)!.label.toLowerCase()}.` : 'Tighten the spread by one and run it again.',
      changed: ['Market making: Practised (fixture game, not validated)'],
      moments: quotes.map((x, r) => ({ at: (r + 0.5) / 4, label: `Round ${r + 1}: ${x.bid}–${x.ask}`, ok: Math.abs((x.bid + x.ask) / 2 - fairAfter(r)) <= 1, detail: `Fair value then: ${fairAfter(r)}` })),
      extra: { pnl: rep.pnl, ref: rep.refPnl },
    }))
  }
  const quote = () => { setQuotes([...quotes, q]); setRound(round + 1) }
  const Step = ({ k }: { k: 'bid' | 'ask' }) => (
    <div className="ar3-stepper">
      <span className="c">{k === 'bid' ? 'You buy at' : 'You sell at'}</span>
      <div className="row"><button className="btn sec sm" onClick={() => setQ({ ...q, [k]: q[k] - 0.5 })}>−</button><b className="h1 num">{q[k].toFixed(1)}</b><button className="btn sec sm" onClick={() => setQ({ ...q, [k]: q[k] + 0.5 })}>+</button></div>
    </div>
  )
  const body = (
    <div className="ar3-market">
      <div className="col" style={{ ['--g' as string]: '20px' }}>
        <p className="b soft" style={{ maxWidth: 560 }}>The contract settles at the sum of three dice. One die shows after each round. Traders hit your bid or lift your offer; some of them already know the answer.</p>
        <div className="row" style={{ ['--g' as string]: '12px' }}>
          {[0, 1, 2].map((i) => <span key={i} className="ar3-die" data-on={shown[i] != null ? '' : undefined}>{shown[i] ?? '?'}</span>)}
          <span className="c" style={{ marginLeft: 12 }}>Round {Math.min(round + 1, 4)} of 4</span>
        </div>
        {!done ? (
          <In key={round} className="row" style={{ ['--g' as string]: '24px' }}>
            <Step k="bid" /><Step k="ask" />
            <div className="col" style={{ ['--g' as string]: '6px' }}><span className="c">Spread {(q.ask - q.bid).toFixed(1)}</span><button className="btn pri" disabled={q.ask <= q.bid} onClick={quote}>Quote round {round + 1}</button></div>
          </In>
        ) : (
          <button className="btn pri lg" style={{ alignSelf: 'flex-start' }} onClick={settle}>Settle at {DICE.reduce((a, b) => a + b, 0)}</button>
        )}
      </div>
      <aside className="ar3-book">
        <div className="row between"><span className="h3">Fills</span><span className="s num">Position {inv > 0 ? '+' : ''}{inv}</span></div>
        {f.length === 0 && <span className="c">No trades yet. Quote to see who takes it.</span>}
        {f.map((x, i) => <In key={i} i={i % 3} className="row between s"><span>R{x.round + 1} · {x.side} at {x.px.toFixed(1)}</span>{done && x.informed && <span className="tag">Informed</span>}</In>)}
        <span className="c" style={{ marginTop: 'auto' }}>Fixture order flow, same seed every run. Code scores P&L, spread, inventory and update speed.</span>
      </aside>
    </div>
  )
  if (embedded) return body
  return <div className="ar3-room"><RoomBar title="Market-making game" onLeave={onLeave} leave="Leave the studio" />{body}</div>
}

/* ═════════════════ M17 customer interview ═════════════════ */
export function CustomerFlow({ onDone, onLeave }: { onDone: Done; onLeave: () => void }) {
  const [part, setPart] = useState<1 | 2>(1)
  const [marked, setMarked] = useState<number[]>([])
  const [asked, setAsked] = useState<string[]>([])
  const found = FACTS.filter((f) => asked.includes(f.by))
  const pitches = asked.filter((a) => ASKS.find((x) => x.id === a)!.kind !== 'good')
  const plantedFound = SCRIPT_LINES.filter((l, i) => l.bad && marked.includes(i)).length
  const falseMarks = marked.filter((i) => !SCRIPT_LINES[i]!.bad).length
  const finish = () =>
    onDone(addResult({
      room: 'customer', flow: 'customer', title: 'Customer interview: canteen', status: 'Counts as proof', headline: `${found.length} of 5 hidden facts. ${pitches.length ? `${pitches.length} pitching or hypothetical turn${pitches.length > 1 ? 's' : ''}.` : 'No pitching.'}`,
      checks: [{ id: 'p1', label: 'Found the planted questions in the script', pass: plantedFound === 3 && !falseMarks, where: 'Part 1', note: `${plantedFound} of 3${falseMarks ? `, ${falseMarks} wrongly marked` : ''}` }, ...FACTS.map((f) => ({ id: f.id, label: f.t, pass: asked.includes(f.by), where: 'Part 2' })), { id: 'pitch', label: 'No pitching or hypothetical turns', pass: !pitches.length, where: 'Part 2', note: `${pitches.length} flagged` }],
      next: found.length < 5 ? `Still hidden: ${FACTS.filter((f) => !asked.includes(f.by)).map((f) => f.t.toLowerCase()).slice(0, 2).join('; ')}.` : 'All five. Now talk to five real customers and log them (outside step).',
      changed: ['Customer interviews: proof added (code counted facts)', 'Founder plan: talk to 5 real customers (outside step, viva-checked)'],
      moments: asked.map((a, i) => { const x = ASKS.find((y) => y.id === a)!; return { at: (i + 0.5) / asked.length, label: x.t, ok: x.kind === 'good', detail: x.reply } }),
      extra: { facts: found.length },
    }))
  return (
    <div className="ar3-room">
      <RoomBar title="Customer interview" onLeave={onLeave} leave="Leave the studio"><span className="tag">Part {part} of 2</span></RoomBar>
      {part === 1 ? (
        <In className="ar3-brief" style={{ maxWidth: 820 }}>
          <h1 className="h1">This script has three bad questions. Mark them.</h1>
          <p className="b soft">Leading, hypothetical or pitching. Tap a line to mark it.</p>
          <ol className="col" style={{ ['--g' as string]: '8px' }}>
            {SCRIPT_LINES.map((l, i) => <li key={i}><button className="ar3-line" data-on={marked.includes(i) ? '' : undefined} onClick={() => setMarked((m) => (m.includes(i) ? m.filter((x) => x !== i) : [...m, i]))}><span className="c num">{i + 1}</span><span className="grow">{l.t}</span>{marked.includes(i) && <span className="tag">Marked</span>}</button></li>)}
          </ol>
          <button className="btn pri" style={{ alignSelf: 'flex-start' }} disabled={!marked.length} onClick={() => setPart(2)}>Check, then meet the customer</button>
          {marked.length > 0 && <span className="c">Code checks this against the planted list when you finish.</span>}
        </In>
      ) : (
        <div className="ar3-cust">
          <div className="col" style={{ ['--g' as string]: '14px' }}>
            <div className="row" style={{ ['--g' as string]: '14px' }}><Plux size={56} /><div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">The canteen owner</span><span className="c">Played by Plux · holds 5 facts she won’t volunteer</span></div></div>
            <div className="ar3-captions" style={{ maxHeight: 340 }}>
              {asked.length === 0 && <p className="c">Pick a question. Ask about what she did, not what she’d do.</p>}
              {asked.map((a) => { const x = ASKS.find((y) => y.id === a)!; return <In key={a} className="col" style={{ ['--g' as string]: '4px' }}><p className="ar3-cap you"><b>You: </b>{x.t}{x.kind !== 'good' && <span className="tag" style={{ marginLeft: 8 }}>{x.kind === 'pitch' ? 'Pitching' : 'Hypothetical'}</span>}</p><p className="ar3-cap them"><b>Owner: </b>{x.reply}</p></In> })}
            </div>
            <div className="ar3-asks">{ASKS.filter((a) => !asked.includes(a.id)).map((a) => <button key={a.id} className="chip" onClick={() => setAsked([...asked, a.id])} disabled={asked.length >= 6}>{a.t}</button>)}</div>
            <div className="row"><span className="c">{asked.length}/6 turns</span><span className="grow" /><button className="btn pri" disabled={!asked.length} onClick={finish}>End the interview</button></div>
          </div>
          <aside className="ar3-facts">
            <span className="h3">Hidden facts</span>
            {FACTS.map((f) => <div key={f.id} className="ar3-fact" data-on={asked.includes(f.by) ? '' : undefined}>{asked.includes(f.by) ? f.t : 'Hidden'}</div>)}
            <span className="c">Code counts which facts surfaced. A scripted good interviewer finds 4 of 5.</span>
          </aside>
        </div>
      )}
    </div>
  )
}

/* ═════════════════ Studio: Sheet, Canvas, Pad ═════════════════ */
function StudioReport({ room, checks, practised, onDone }: { room: string; checks: Check[]; practised?: boolean; onDone: Done }) {
  return <button className="btn pri" style={{ alignSelf: 'flex-start' }} onClick={() => onDone(addResult({ room, flow: ROOMS[room]!.flow, title: ROOMS[room]!.title, status: practised ? 'Practised' : 'Counts as proof', headline: `${checks.filter((c) => c.pass).length} of ${checks.length} checks pass.`, checks, next: checks.find((c) => !c.pass) ? `Fix: ${checks.find((c) => !c.pass)!.label.toLowerCase()}.` : 'All checks pass. Save it to your notebook.', changed: practised ? ['Content rubric: Practised until its κ gate passes'] : [`${ROOMS[room]!.title}: proof added (code checks)`], moments: checks.map((c, i) => ({ at: (i + 0.5) / checks.length, label: c.label, ok: c.pass })) }))}>Hand it in</button>
}
export function SheetFlow({ onDone, onLeave }: { onDone: Done; onLeave: () => void }) {
  const truth = sheetTruth()
  const [v, setV] = useState<Record<string, string>>({})
  const rows: [keyof typeof truth, string, string][] = [['margin', 'Margin per month', 'price − cost'], ['life', 'Customer lifetime (months)', '1 ÷ churn'], ['ltv', 'Lifetime value', 'margin × lifetime'], ['payback', 'Payback (months)', 'CAC ÷ margin']]
  const checks: Check[] = rows.map(([k, l]) => ({ id: k, label: l, pass: Math.abs(Number(v[k]) - truth[k]) <= truth[k] * 0.01, where: `Cell ${l}`, note: v[k] ? `You: ${v[k]}` : 'Empty' }))
  return (
    <div className="ar3-room"><RoomBar title="Numbers case: unit economics" onLeave={onLeave} leave="Leave the studio" />
      <In className="ar3-brief" style={{ maxWidth: 820 }}>
        <p className="b soft">A tiffin subscription: ₹400 a month, ₹160 to serve, ₹1,200 to win a customer, 10% leave each month. Is a customer worth it?</p>
        <div className="ar3-sheet">{rows.map(([k, l, f]) => <label key={k} className="ar3-cell" data-ok={v[k] ? (checks.find((c) => c.id === k)!.pass ? 'y' : 'n') : undefined}><span className="s">{l}</span><span className="c">{f}</span><input className="ar3-input num" inputMode="decimal" value={v[k] ?? ''} onChange={(e) => setV({ ...v, [k]: e.target.value })} /></label>)}</div>
        <span className="c">Code recomputes every cell as you type.</span>
        <StudioReport room="sheet" checks={checks} onDone={onDone} />
      </In>
    </div>
  )
}
const CONTRAST: Record<string, number> = { '#a3a3a3': 2.5, '#767676': 4.54, '#595959': 7, '#2b2b2b': 14.4 }
export function CanvasFlow({ onDone, onLeave }: { onDone: Done; onLeave: () => void }) {
  const [ink, setInk] = useState(INKS[0]!)
  const [h, setH] = useState(20)
  const [gap, setGap] = useState(6)
  const [err, setErr] = useState(false)
  const checks: Check[] = [
    { id: 'ink', label: 'Body text 4.5:1 or better', pass: CONTRAST[ink]! >= 4.5, where: 'Body text', note: `${CONTRAST[ink]}:1` },
    { id: 'tap', label: 'Button at least 24px tall', pass: h >= 24, where: 'Join button', note: `${h}px` },
    { id: 'grid', label: 'Gaps on the 8px grid', pass: gap % 8 === 0, where: 'Form', note: `${gap}px` },
    { id: 'err', label: 'An error state for the email field', pass: err, where: 'Email field' },
  ]
  return (
    <div className="ar3-room"><RoomBar title="Fix this screen" onLeave={onLeave} leave="Leave the studio" />
      <div className="ar3-canvas">
        <div className="ar3-artboard" style={{ gap }}>
          <b style={{ color: '#111', fontSize: 20 }}>Join the study circle</b>
          <span style={{ color: ink, fontSize: 14 }}>Meet twice a week to work through past papers.</span>
          <span className="ar3-field" data-err={err ? '' : undefined}>email{err && <small>Enter an email like name@mail.com</small>}</span>
          <span className="ar3-cta" style={{ height: h }}>Join</span>
        </div>
        <div className="col" style={{ ['--g' as string]: '16px' }}>
          <span className="h3">Fix it</span>
          <div className="row wrap">{INKS.map((i) => <button key={i} className="chip" data-on={ink === i ? '' : undefined} onClick={() => setInk(i)}>Ink {i}</button>)}</div>
          <div className="row wrap">{[20, 32, 44].map((x) => <button key={x} className="chip" data-on={h === x ? '' : undefined} onClick={() => setH(x)}>Button {x}px</button>)}</div>
          <div className="row wrap">{[6, 8, 16].map((x) => <button key={x} className="chip" data-on={gap === x ? '' : undefined} onClick={() => setGap(x)}>Gap {x}px</button>)}</div>
          <button className="chip" data-on={err ? '' : undefined} onClick={() => setErr(!err)}>Add an error state</button>
          <ul className="col" style={{ ['--g' as string]: '6px' }}>{checks.map((c) => <li key={c.id} className="row s"><i className="ar3-tick" data-on={c.pass ? '' : undefined} />{c.label}<span className="c">{c.note}</span></li>)}</ul>
          <StudioReport room="canvas" checks={checks} onDone={onDone} />
        </div>
      </div>
    </div>
  )
}
export function PadFlow({ onDone, onLeave }: { onDone: Done; onLeave: () => void }) {
  const [t, setT] = useState('')
  const words = t.trim() ? t.trim().split(/\s+/).length : 0
  const paras = t.split(/\n\s*\n/).filter((p) => p.trim()).length
  const checks: Check[] = [
    { id: 'len', label: '150 words or fewer, at least 80', pass: words >= 80 && words <= 150, where: 'Whole answer', note: `${words} words` },
    { id: 'shape', label: 'Three parts: open, body, close', pass: paras >= 3, where: 'Paragraphs', note: `${paras} found` },
    { id: 'sides', label: 'Gives both sides', pass: /however|on the other hand|but /i.test(t), where: 'Body' },
    { id: 'decide', label: 'Ends with a decision', pass: /I would|so I|my call|I'd/i.test(t.split(/\n\s*\n/).pop() ?? ''), where: 'Close' },
  ]
  return (
    <div className="ar3-room"><RoomBar title="Answer writing" onLeave={onLeave} leave="Leave the studio"><span className="c num">{words}/150</span></RoomBar>
      <In className="ar3-brief" style={{ maxWidth: 820 }}>
        <p className="h2">Should first-years get a fixed timetable, or choose their own electives? Both sides, then decide.</p>
        <textarea className="ar3-input" rows={10} value={t} onChange={(e) => setT(e.target.value)} placeholder="Write here. Leave a blank line between parts." />
        <ul className="row wrap">{checks.map((c) => <li key={c.id} className="chip" data-on={c.pass ? '' : undefined}>{c.label}</li>)}</ul>
        <span className="c">Shape and length are checked by code. The content rubric shows as Practised until its κ gate passes.</span>
        <StudioReport room="pad" checks={checks} practised onDone={onDone} />
      </In>
    </div>
  )
}

/* ═════════════════ R-363 Quant path: learn, practise, Quant-format mock ═════════════════ */
export function QuantFlow({ onDone, onLeave }: { onDone: Done; onLeave: () => void }) {
  const { quant } = useArena()
  const [stage, setStage] = useState<'learn' | 'practise' | 'mock'>(quant.practised ? 'mock' : quant.learned ? 'practise' : 'learn')
  const [guess, setGuess] = useState<string | null>(null)
  const [part, setPart] = useState(0) // mock: 0 sprint, 1 probability, 2 market
  const [sprint, setSprint] = useState<{ score: number; reached: number } | null>(null)
  const [ans, setAns] = useState<Record<string, number>>({})
  const probQs = QUANT.slice(3)
  const stages = [['learn', 'Learn'], ['practise', 'Practise'], ['mock', 'Quant online test']] as const
  const finish = (pnl: number, mchecks: Check[]) => {
    setQuant({ mocked: true })
    const right = probQs.filter((q) => ans[q.id] === q.right).length
    onDone(addResult({
      room: 'quantpath', flow: 'quant', title: 'Quant online test (reported format)', status: 'Fixture',
      headline: `Sprint ${sprint?.score ?? 0}, items ${right}/${probQs.length}, market ${pnl >= 0 ? '+' : ''}${pnl.toFixed(1)}.`,
      checks: [{ id: 'sp', label: 'Sprint: reached half the set', pass: (sprint?.reached ?? 0) >= 10, where: 'Part 1', note: `${sprint?.reached ?? 0} reached` }, ...probQs.map((q, i) => ({ id: q.id, label: q.skill, pass: ans[q.id] === q.right, where: `Part 2 · Q${i + 1}`, note: q.source })), ...mchecks.map((c) => ({ ...c, where: `Part 3 · ${c.where}` }))],
      next: 'This is a fixture of the reported format. Firm formats are labelled “reported” until checked.',
      changed: ['Quant goal: dice and expectation, a first mock result (fixture)', ...probQs.filter((q) => ans[q.id] === q.right).map((q) => `${q.skill}: proof added (exact answer)`)],
      moments: [{ at: 0.15, label: 'Sprint', ok: (sprint?.reached ?? 0) >= 10 }, ...probQs.map((q, i) => ({ at: 0.4 + i * 0.12, label: q.skill, ok: ans[q.id] === q.right, detail: q.why })), { at: 0.88, label: 'Market round', ok: pnl > 0 }],
    }))
  }
  return (
    <div className="ar3-room">
      <RoomBar title="Quant path" onLeave={onLeave}>
        <nav className="row" style={{ ['--g' as string]: '4px' }}>{stages.map(([id, t], i) => <button key={id} className="chip" data-on={stage === id ? '' : undefined} onClick={() => setStage(id)}>{i + 1}. {t}{(id === 'learn' && quant.learned) || (id === 'practise' && quant.practised) ? ' ✓' : ''}</button>)}</nav>
      </RoomBar>
      {stage === 'learn' && (
        <In className="ar3-brief" style={{ maxWidth: 900 }}>
          <span className="c">Board scene · two dice</span>
          <h1 className="h1">Before we count: what’s the chance two dice sum to 7?</h1>
          <div className="row">{['1/12', '1/6', '7/36'].map((g) => <button key={g} className="chip" data-on={guess === g ? '' : undefined} onClick={() => setGuess(g)}>{g}</button>)}</div>
          <div className="ar3-grid36">
            {Array.from({ length: 36 }, (_, i) => { const a = Math.floor(i / 6) + 1, b = (i % 6) + 1; return <span key={i} data-on={guess && a + b === 7 ? '' : undefined} style={{ transitionDelay: `${(a + b === 7 ? a : 0) * 60}ms` }}>{a}+{b}</span> })}
          </div>
          {guess && <In className="b">You said {guess}. Six of the 36 squares sum to 7, so it’s <b>1/6</b>. {guess === '1/6' ? 'Right before the reveal.' : 'Counting the grid is the habit to keep.'}</In>}
          <button className="btn pri" style={{ alignSelf: 'flex-start' }} disabled={!guess} onClick={() => { setQuant({ learned: true }); setStage('practise') }}>Practise three like it</button>
        </In>
      )}
      {stage === 'practise' && <PracticeFlow embedded qs={QUANT.slice(0, 3)} title="Quant practice" roomId="quantpath" onLeave={onLeave} onDone={() => { setQuant({ practised: 3 }); setStage('mock') }} />}
      {stage === 'mock' && (
        <div className="col" style={{ ['--g' as string]: '16px', padding: '24px 40px' }}>
          <div className="row" style={{ ['--g' as string]: '6px' }}>{['Mental maths sprint', 'Probability and sequences', 'Market-making round'].map((t, i) => <span key={t} className="tag" style={{ background: i === part ? 'var(--w-hi)' : undefined, color: i === part ? 'var(--w-hi-ink)' : undefined }}>{i + 1}. {t}</span>)}<span className="c" style={{ marginLeft: 8 }}>Reported format · this fixture runs a 20-item, 2-minute sprint</span></div>
          {part === 0 && <SprintFlow embedded n={20} secs={120} onLeave={onLeave} onDone={() => undefined} onEmbeddedDone={(s) => { setSprint(s); setPart(1) }} />}
          {part === 1 && (
            <div className="col" style={{ ['--g' as string]: '22px', maxWidth: 820 }}>
              {probQs.map((q) => <div key={q.id} className="col" style={{ ['--g' as string]: '10px' }}><span className="h2">{q.q}</span><div className="ar3-opts">{q.options.map((o, i) => <Opt key={o} on={ans[q.id] === i} onClick={() => setAns({ ...ans, [q.id]: i })}>{o}</Opt>)}</div></div>)}
              <button className="btn pri" style={{ alignSelf: 'flex-start' }} onClick={() => setPart(2)}>On to the market round</button>
            </div>
          )}
          {part === 2 && <MarketFlow embedded onLeave={onLeave} onDone={() => undefined} onEmbeddedDone={finish} />}
        </div>
      )}
    </div>
  )
}

/** Opens the right flow for a room */
export function RunRoom({ roomId, onDone, onLeave, board }: { roomId: string; onDone: Done; onLeave: () => void; board?: boolean }) {
  const r = ROOMS[roomId]!
  const p = { onDone, onLeave }
  switch (r.flow) {
    case 'mock': return <MockFlow roomId={roomId} {...p} />
    case 'practice': return <PracticeFlow {...p} />
    case 'interview': return <InterviewFlow roomId={roomId} board={board} {...p} />
    case 'sprint': return <SprintFlow {...p} />
    case 'market': return <MarketFlow {...p} />
    case 'customer': return <CustomerFlow {...p} />
    case 'sheet': return <SheetFlow {...p} />
    case 'canvas': return <CanvasFlow {...p} />
    case 'pad': return <PadFlow {...p} />
    case 'quant': return <QuantFlow {...p} />
  }
}

/** The report card every home variant lands on after a run (STU-05): status, checks with places, rubric agreement,
 *  what changed, Save on wrong and flagged only, one next step. The Report screen explores other shapes of it. */
export function ReportCard({ r, onAgain, onBack }: { r: Result; onAgain: () => void; onBack: () => void }) {
  const { saved } = useArena()
  return (
    <div className="ar3-room">
      <RoomBar title={r.title} onLeave={onBack} leave="Arena" />
      <div className="ar3-report">
        <In className="col" style={{ ['--g' as string]: '14px' }}>
          <span className="row" style={{ ['--g' as string]: '8px' }}><span className="tag">{r.status}</span><span className="c">{r.when}</span></span>
          <h1 className="h1" style={{ maxWidth: 720 }}>{r.headline}</h1>
          <ul className="col" style={{ ['--g' as string]: '8px' }}>
            {r.checks.map((c) => <li key={c.id} className="ar3-check"><i className="ar3-tick" data-on={c.pass ? '' : undefined} /><span className="grow">{c.label}</span><span className="c">{c.where}{c.note ? ` · ${c.note}` : ''}</span></li>)}
          </ul>
          {r.rubric && (
            <div className="card sunk tight col" style={{ ['--g' as string]: '8px' }}>
              <span className="h3">Three gradings per criterion</span>
              {r.rubric.map((c) => <div key={c.name} className="row s"><span style={{ width: 140 }}>{c.name}</span><span className="num">{c.grades.join(' · ')}</span><span className="c">{agreed(c.grades) ? 'Agree, counts' : 'Split, not counted'}</span></div>)}
            </div>
          )}
          {r.extra?.line && <button className="chip line" onClick={() => { try { void navigator.clipboard.writeText(String(r.extra!.line)) } catch { /* no clipboard */ } }}>{String(r.extra.line)} · Copy, no spoilers</button>}
        </In>
        <In i={1} className="col" style={{ ['--g' as string]: '16px' }}>
          <div className="card col" style={{ ['--g' as string]: '8px' }}>
            <span className="h3">What changed</span>
            {r.changed.map((c) => <span key={c} className="s">{c}</span>)}
          </div>
          {r.saveable && r.saveable.length > 0 && (
            <div className="card col" style={{ ['--g' as string]: '8px' }}>
              <span className="h3">Keep what went wrong</span>
              {r.saveable.map((s) => <div key={s.id} className="col" style={{ ['--g' as string]: '2px' }}><span className="s">{s.t}</span><span className="c">{s.fix}</span></div>)}
              <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} disabled={r.saveable.every((s) => saved.includes(s.id))} onClick={() => saveToNotebook(r.saveable!.map((s) => s.id))}>{r.saveable.every((s) => saved.includes(s.id)) ? 'In your notebook' : `Save ${r.saveable.length} to notebook`}</button>
            </div>
          )}
          <div className="card up col" style={{ ['--g' as string]: '10px' }}>
            <span className="h3">Next</span><span className="s">{r.next}</span>
            <div className="row"><button className="btn pri sm" onClick={onAgain}>Another round</button><button className="btn txt" onClick={onBack}>Back to Arena</button></div>
          </div>
        </In>
      </div>
    </div>
  )
}
