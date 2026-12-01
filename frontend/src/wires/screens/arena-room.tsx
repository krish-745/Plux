/*
 * Arena room: the live session, full screen. One script (the technical round), four rooms to hold it in:
 *   Calm        Plux as a character, subtitles, one round button      Call   a video call you already know
 *   Whiteboard  the thinking surface first, voice second              Script the words are the room
 * Every room keeps the session's shape (opener, free turns, a close code triggers) and costs nothing mid-way.
 * Hold the button (or Space) to answer; Plux thinks, then asks the next line.
 */
import { useEffect, useRef, useState } from 'react'
import { In, Ph, Pin, Plux, type Screen } from '../kit'
import './arena.css'

const SCRIPT = [
  { them: 'Design a rate limiter for our public API. Where do you start?', you: 'First, is the limit per user or per API key? And what happens to a request over the limit?' },
  { them: 'Per key, and over the limit we return 429. Keys can be shared by a whole team.', you: 'Then a token bucket per key in Redis, refilled every second, so short bursts are fine.' },
  { them: 'Why a bucket and not a sliding window?', you: 'Sliding window is more exact, I think. The bucket is cheaper and allows bursts.' },
  { them: 'Redis goes down for a minute. What happens?', you: 'Hmm. We could just let requests through? Or keep a small local count on each server.' },
  { them: 'Good. That’s the round. Thanks.', you: '' },
]
const REFLEX = ['Okay.', 'Achha, okay.', 'Right.', 'Mm, go on.']

/** The session: which turn, whether you're holding to talk, whether Plux is thinking. Space works too. */
function useSession(start = 2) {
  const [turn, setTurn] = useState(start)
  const [hold, setHold] = useState(false)
  const [think, setThink] = useState(false)
  const t = useRef<number | undefined>(undefined)
  const down = () => { if (!think && turn < SCRIPT.length - 1) setHold(true) }
  const up = () => {
    if (!hold) return
    setHold(false); setThink(true)
    t.current = window.setTimeout(() => { setThink(false); setTurn((x) => Math.min(x + 1, SCRIPT.length - 1)) }, 1100)
  }
  useEffect(() => {
    const kd = (e: KeyboardEvent) => { if (e.code === 'Space' && !e.repeat) { e.preventDefault(); down() } }
    const ku = (e: KeyboardEvent) => { if (e.code === 'Space') { e.preventDefault(); up() } }
    window.addEventListener('keydown', kd); window.addEventListener('keyup', ku)
    return () => { window.removeEventListener('keydown', kd); window.removeEventListener('keyup', ku) }
  })
  useEffect(() => () => window.clearTimeout(t.current), [])
  const done = turn === SCRIPT.length - 1
  const phase = turn === 0 ? 'Opener' : done ? 'Close' : 'Free talk'
  const clock = `${String(2 + turn * 3).padStart(2, '0')}:${turn % 2 ? '41' : '13'}`
  return { turn, hold, think, down, up, done, phase, clock, line: SCRIPT[turn]! }
}
type S = ReturnType<typeof useSession>

const Bars = () => <span className="ar-bars">{Array.from({ length: 7 }, (_, i) => <i key={i} />)}</span>
const Think = () => <span className="ar-think" aria-label="Plux is thinking"><i /><i /><i /></span>

function Talk({ s, size = 96 }: { s: S; size?: number }) {
  return (
    <button className="ar-talk" style={{ width: size, height: size }} data-on={s.hold ? '' : undefined} disabled={s.done}
      onPointerDown={s.down} onPointerUp={s.up} onPointerLeave={s.up} aria-label="Hold to talk (Space)">
      {s.hold ? <Bars /> : s.done ? 'Done' : 'Hold'}
    </button>
  )
}

function Shape({ s }: { s: S }) {
  return (
    <div className="row" style={{ ['--g' as string]: '6px' }}>
      {['Opener', 'Free talk', 'Close'].map((p) => (
        <span key={p} className="row" style={{ ['--g' as string]: '6px' }}>
          <i style={{ width: p === 'Free talk' ? 64 : 24, height: 4, borderRadius: 2, background: p === s.phase ? 'var(--w-text)' : 'var(--w-4)' }} />
          <span className="c" style={{ color: p === s.phase ? 'var(--w-text)' : undefined }}>{p}</span>
        </span>
      ))}
    </div>
  )
}

/* 1 ─ Calm: Plux breathing in the middle, its words as subtitles, one round button. Nothing else asks for you. */
function Calm() {
  const s = useSession()
  return (
    <div style={{ position: 'relative', minHeight: '100dvh', display: 'grid', placeItems: 'center' }}>
      <div style={{ position: 'fixed', top: 0, left: 0, right: 0, height: 3, background: 'var(--w-2)' }}><i style={{ display: 'block', height: '100%', width: `${(s.turn / 4) * 100}%`, background: 'var(--w-text)', transition: 'width 600ms var(--ease)' }} /></div>
      <In i={0} className="row between" style={{ position: 'fixed', top: 28, left: 40, right: 40 }}>
        <Shape s={s} />
        <span className="row" style={{ ['--g' as string]: '16px' }}><span className="h3 num">{s.clock} <span className="faint">/ 15:00</span></span><button className="btn sec sm">End</button></span>
      </In>
      <div className="col" style={{ alignItems: 'center', ['--g' as string]: '28px', marginTop: -160 }}>
        <In i={1}><span className="ar-breathe" style={{ display: 'inline-block' }}><Plux size={180} /></span></In>
        <In i={2} className="c">Plux as your interviewer · Technical round</In>
      </div>
      <div style={{ position: 'fixed', left: 0, right: 0, bottom: 250, display: 'grid', placeItems: 'center' }}>
        <p key={s.turn + (s.think ? 't' : '')} className="h1 ar-swap" style={{ maxWidth: 760, textAlign: 'center' }}>
          {s.think ? <Think /> : s.hold ? <span className="soft">{REFLEX[s.turn % REFLEX.length]}</span> : s.line.them}
        </p>
      </div>
      <div className="col" style={{ position: 'fixed', left: 0, right: 0, bottom: 40, alignItems: 'center', ['--g' as string]: '12px' }}>
        <Talk s={s} />
        <span className="row" style={{ ['--g' as string]: '16px' }}><button className="btn txt">Say it again</button><button className="btn txt">Slower</button><button className="btn txt">Type instead</button></span>
      </div>
      <Pin n={1} float style={{ left: 40, top: 80 }}>Subtitles, not a transcript: only the line in play is on screen. While you talk Plux only says reflex words (“Achha, okay.”), never a verdict.</Pin>
    </div>
  )
}

/* 2 ─ Call: the video call students already know. Plux's tile, yours, live captions, a scratchpad on the side. */
function Call() {
  const s = useSession()
  const [cc, setCc] = useState(true)
  return (
    <div style={{ minHeight: '100dvh' }}>
      <div className="ar-call">
        <In i={0} className="ar-tile">
          <span className="ar-breathe" style={{ display: 'inline-block' }}><Plux size={180} /></span>
          <span className="tag" style={{ position: 'absolute', left: 16, top: 16 }}>Plux · Interviewer</span>
          <span className="tag num" style={{ position: 'absolute', right: 16, top: 16 }}>{s.clock} / 15:00</span>
          {cc && <p key={s.turn + (s.think ? 't' : '')} className="ar-cc ar-swap">{s.think ? <Think /> : s.line.them}</p>}
        </In>
        <div className="col" style={{ ['--g' as string]: '16px' }}>
          <In i={1} className="ar-tile" style={{ height: 210 }}>
            <span style={{ width: 72, height: 72, borderRadius: '50%', background: 'var(--w-4)', display: 'grid', placeItems: 'center', fontWeight: 700 }}>You</span>
            <span className="tag" style={{ position: 'absolute', left: 12, bottom: 12 }}>Camera off</span>
            {s.hold && <span style={{ position: 'absolute', right: 14, bottom: 12 }}><Bars /></span>}
          </In>
          <In i={2} className="ar-tile" style={{ flex: 1, placeItems: 'stretch', padding: 20 }}>
            <div className="col" style={{ ['--g' as string]: '10px' }}>
              <span className="row between"><span className="k">Scratchpad</span><span className="c">Only you see this</span></span>
              <Ph label="Sketch your design" h={180} />
              <p className="s soft" style={{ fontFamily: 'ui-monospace, monospace', fontSize: 13 }}>bucket per key · refill 1/s · Redis INCR + TTL</p>
            </div>
          </In>
        </div>
      </div>
      <div className="ar-bar">
        <button className="ar-round" onClick={() => setCc((x) => !x)} aria-pressed={cc} style={{ background: cc ? 'var(--w-4)' : undefined, fontSize: 13, fontWeight: 700 }}>CC</button>
        <Talk s={s} size={64} />
        <button className="btn sec" style={{ height: 52 }}>End round</button>
      </div>
      <Pin n={1} float style={{ right: 40, bottom: 110 }}>Zero learning curve: it’s a call. The scratchpad is private, like paper in a real interview.</Pin>
    </div>
  )
}

/* 3 ─ Whiteboard: system design is drawn, so the board is the room. The question is a sticky; Plux sits in the corner. */
function Whiteboard() {
  const s = useSession()
  const nodes = [
    { t: 'Client', x: 120, y: 340 },
    { t: 'API gateway', x: 380, y: 340 },
    { t: 'Token bucket · per key', x: 660, y: 260, hot: true },
    { t: 'Redis', x: 700, y: 440 },
    { t: 'Local count (fallback)', x: 980, y: 440, ghost: s.turn < 3 },
  ]
  return (
    <div style={{ position: 'relative', minHeight: '100dvh', overflow: 'hidden' }}>
      <div className="ar-board" />
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }} aria-hidden>
        {[[204, 368, 380, 368], [510, 368, 660, 290], [760, 316, 760, 440], [782, 468, 980, 468]].map(([a, b, c, d], i) => (
          <line key={i} x1={a} y1={b} x2={c} y2={d} stroke="var(--w-line-2)" strokeWidth={2} strokeDasharray={i === 3 && s.turn < 3 ? '6 6' : undefined} />
        ))}
      </svg>
      {nodes.map((n, i) => (
        <In key={n.t} i={i + 1} className={`ar-node${n.hot ? ' hot' : ''}`} style={{ left: n.x, top: n.y, opacity: n.ghost ? 0.35 : 1 }}>{n.t}</In>
      ))}
      <In i={0} className="ar-sticky" style={{ left: 120, top: 96 }}>
        <span className="k" style={{ color: 'var(--w-soft)' }}>The brief</span>
        <p className="h3" style={{ marginTop: 6 }}>Design a rate limiter for our public API.</p>
      </In>
      <div className="row" style={{ position: 'absolute', top: 24, right: 32, ['--g' as string]: '16px' }}>
        <Shape s={s} /><span className="h3 num">{s.clock}</span><button className="btn sec sm">End</button>
      </div>
      <In i={6} className="card up" style={{ position: 'absolute', right: 32, top: 96, width: 340, padding: 20 }}>
        <div className="row" style={{ ['--g' as string]: '12px', alignItems: 'flex-start' }}>
          <Plux size={40} />
          <p key={s.turn + (s.think ? 't' : '')} className="b ar-swap" style={{ paddingTop: 6 }}>{s.think ? <Think /> : s.line.them}</p>
        </div>
      </In>
      <div className="row" style={{ position: 'absolute', left: '50%', bottom: 36, transform: 'translateX(-50%)', ['--g' as string]: '10px', padding: 8, borderRadius: 999, background: 'var(--w-2)', boxShadow: '0 0 0 1px var(--w-line)' }}>
        {['Box', 'Arrow', 'Note'].map((t) => <button key={t} className="btn sec sm">{t}</button>)}
        <span style={{ width: 1, height: 24, background: 'var(--w-line-2)' }} />
        <Talk s={s} size={52} />
      </div>
      <Pin n={1} float style={{ left: 420, top: 120 }}>Plux reads the board as you build it: “Redis goes down” arrives once the Redis box exists.</Pin>
    </div>
  )
}

/* 4 ─ Script: a play script. The line in play is huge; earlier lines rise and fade. Your lines appear as you say them. */
function Script() {
  const s = useSession(1)
  const lines: { who: string; t: string; you?: boolean }[] = []
  for (let i = 0; i <= s.turn; i++) {
    lines.push({ who: 'Interviewer', t: SCRIPT[i]!.them })
    if (i < s.turn) lines.push({ who: 'You', t: SCRIPT[i]!.you, you: true })
  }
  if (s.hold) lines.push({ who: 'You', t: '…', you: true })
  const last = lines.length - 1
  return (
    <div style={{ minHeight: '100dvh', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', padding: '0 120px 200px' }}>
      <div className="row between" style={{ position: 'fixed', top: 28, left: 40, right: 40 }}>
        <span className="row" style={{ ['--g' as string]: '12px' }}><Plux size={28} /><span className="h3">Technical round</span><span className="c">Scene 1 · a rate limiter</span></span>
        <span className="row" style={{ ['--g' as string]: '16px' }}><Shape s={s} /><span className="h3 num">{s.clock}</span><button className="btn sec sm">End</button></span>
      </div>
      <div className="ar-lines">
        {lines.map((l, i) => {
          const far = last - i
          return (
            <div key={i} className="ar-line ar-swap" style={{ opacity: far === 0 ? 1 : far === 1 ? 0.45 : 0.18 }}>
              <span className="who">{l.who}</span>
              <p className={far === 0 ? 'd2' : 'h2'} style={{ color: l.you && far === 0 ? 'var(--w-soft)' : undefined }}>{l.t}</p>
            </div>
          )
        })}
        {s.think && <div className="ar-line"><span className="who">Interviewer</span><span style={{ paddingTop: 14 }}><Think /></span></div>}
      </div>
      <div className="row" style={{ position: 'fixed', left: 120, bottom: 48, ['--g' as string]: '20px' }}>
        <Talk s={s} size={72} />
        <div className="col" style={{ ['--g' as string]: '2px' }}><span className="h3">Hold Space to answer</span><span className="c">Mistakes cost nothing here. Feedback comes after.</span></div>
      </div>
      <Pin n={1} float style={{ right: 40, top: 80 }}>Script format makes the turn-taking obvious and leaves a readable record without a chat log.</Pin>
    </div>
  )
}

export const arenaRoom: Screen = {
  id: 'arena-room',
  label: 'Arena room',
  tab: 'Arena',
  variants: [
    { name: 'Calm', bare: true, axis: 'Plux as a character, subtitles, one round button', render: () => <Calm /> },
    { name: 'Call', bare: true, axis: 'the video call you already know, plus a private scratchpad', render: () => <Call /> },
    { name: 'Whiteboard', bare: true, axis: 'the board is the room; voice is second', render: () => <Whiteboard /> },
    { name: 'Script', bare: true, axis: 'the words are the room: a play script that rises', render: () => <Script /> },
  ],
}
