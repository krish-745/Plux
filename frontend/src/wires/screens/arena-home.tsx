/*
 * Arena home: choosing what to rehearse before something counts. Four answers to "what do I pick by?":
 *   Pre-match  by who you'll face      Briefing  by the date that's coming
 *   Stage      by the scene and how hard to play it     Prove  by the card you want proof for
 */
import { useState } from 'react'
import { In, Pin, Plux, Ring, Tile, type Screen } from '../kit'
import './arena.css'

const ROOMS = [
  { id: 'tech', g: 'T', title: 'Technical round', who: 'Backend interviewer', long: 'Backend interviewer at a product company', brief: 'Design a rate limiter out loud. It pushes on trade-offs and on what breaks.', mins: 15, style: [['Pushes on trade-offs', 4], ['Interrupts', 2], ['Asks for numbers', 3]] as [string, number][], best: 'Solid on 3 of 4', last: 'Last Tuesday' },
  { id: 'trees', g: 'P', title: 'Practice: trees', who: 'Past papers, hints free', long: 'Four past-paper questions on AVL trees and heaps', brief: 'Take a nudge whenever you’re stuck. Hints never cost points.', mins: 8, style: [['Pushes on trade-offs', 1], ['Interrupts', 0], ['Asks for numbers', 2]] as [string, number][], best: '13 of 19 alone', last: 'Yesterday' },
  { id: 'viva', g: 'V', title: 'Project viva', who: 'Your examiner', long: 'Asks about the chat app you built', brief: 'Explain one design choice in your own project, then defend it.', mins: 10, style: [['Pushes on trade-offs', 3], ['Interrupts', 3], ['Asks for numbers', 1]] as [string, number][], best: 'Split, not counted', last: '2 weeks ago' },
  { id: 'pitch', g: '₹', title: 'Seed pitch', who: 'An angel investor', long: 'Has heard 40 pitches this month', brief: 'Two minutes to pitch, then questions. It ends at 12 turns.', mins: 15, style: [['Pushes on trade-offs', 2], ['Interrupts', 4], ['Asks for numbers', 4]] as [string, number][], best: 'Not tried', last: '' },
  { id: 'prof', g: 'P', title: 'Meet a professor', who: 'Runs a systems lab', long: 'You want a summer project', brief: 'Ask for a project in five minutes without wasting theirs.', mins: 10, style: [['Pushes on trade-offs', 1], ['Interrupts', 1], ['Asks for numbers', 1]] as [string, number][], best: 'Not tried', last: '' },
]
const YOU: [string, number][] = [['Problem solving', 3], ['Trade-offs', 2], ['Clarity', 3], ['Edge cases', 1]]

const Pips = ({ n, of = 4 }: { n: number; of?: number }) => (
  <span className="row" style={{ ['--g' as string]: '4px' }}>{Array.from({ length: of }, (_, i) => <i key={i} style={{ width: 22, height: 6, borderRadius: 3, background: i < n ? 'var(--w-text)' : 'var(--w-4)' }} />)}</span>
)

/* 1 ─ Pre-match: you in one corner, the person you'll face in the other. Pick an opponent, the far corner swaps. */
function PreMatch() {
  const [pick, setPick] = useState(0)
  const r = ROOMS[pick]!
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end', marginBottom: 28 }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="k">Arena · practice before it counts</span>
          <h1 className="d2">Who do you want to face?</h1>
        </div>
        <span className="c">Nothing here changes your cards until you’re graded</span>
      </In>
      <In i={1} className="ar-vs">
        <div className="ar-corner">
          <div className="row" style={{ ['--g' as string]: '14px' }}>
            <span style={{ width: 64, height: 64, borderRadius: 20, background: 'var(--w-4)', display: 'grid', placeItems: 'center', fontWeight: 700 }}>You</span>
            <div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">Backend engineer</span><span className="c">From your last 3 graded rounds</span></div>
          </div>
          <div className="col" style={{ ['--g' as string]: '14px', marginTop: 12 }}>
            {YOU.map(([k, v]) => <div key={k} className="ar-stat"><span className="s">{k}</span><Pips n={v} /><span className="c num">{v}/4</span></div>)}
          </div>
          <p className="c" style={{ marginTop: 'auto' }}>Weakest: edge cases. Rooms that push on it are marked.</p>
        </div>
        <div className="ar-vs-mid">vs</div>
        <div className="ar-corner them" key={r.id}>
          <div className="row ar-swap" style={{ ['--g' as string]: '14px' }}>
            <span style={{ position: 'relative' }}><Plux size={64} /><b style={{ position: 'absolute', right: -6, bottom: -4, width: 26, height: 26, borderRadius: 8, background: 'var(--w-hi)', color: 'var(--w-hi-ink)', display: 'grid', placeItems: 'center', fontSize: 13 }}>{r.g}</b></span>
            <div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">{r.title}</span><span className="c">Plux plays: {r.long}</span></div>
          </div>
          <div className="col ar-swap" style={{ ['--g' as string]: '14px', marginTop: 12 }}>
            {r.style.map(([k, v]) => <div key={k} className="ar-stat"><span className="s">{k}</span><Pips n={v} /><span className="c num">{v}/4</span></div>)}
          </div>
          <p className="s soft ar-swap" style={{ maxWidth: 420 }}>{r.brief}</p>
          <div className="row ar-swap" style={{ marginTop: 'auto' }}>
            <button className="btn pri lg">Enter the room · {r.mins} min</button>
            <span className="c">{r.last ? `Last time: ${r.best}` : 'First time'}</span>
          </div>
        </div>
      </In>
      <In i={2} className="ar-roster" style={{ marginTop: 16 }}>
        {ROOMS.map((x, i) => (
          <button key={x.id} className="ar-face" data-on={i === pick ? '' : undefined} onClick={() => setPick(i)}>
            <span className="row" style={{ ['--g' as string]: '10px' }}><Plux size={28} /><span className="h3">{x.title}</span></span>
            <span className="c" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '100%' }}>{x.who} · {x.mins} min</span>
            {(x.id === 'tech' || x.id === 'pitch') && <span className="tag" style={{ background: i === pick ? '#d4d4d4' : undefined, color: i === pick ? '#222' : undefined }}>Pushes on edge cases</span>}
          </button>
        ))}
      </In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Stats on both sides use one scale, so “it pushes on trade-offs, you’re weakest there” reads at a glance.</Pin>
    </div>
  )
}

/* 2 ─ Briefing: the real OA is the destination; rehearsals are slots on the runway to it. */
function Briefing() {
  const days = ['Today', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', '14 Dec']
  const slots: Record<number, string> = { 0: 'Trees practice', 3: 'OA mock 1', 6: 'Technical round', 9: 'OA mock 2' }
  const [sel, setSel] = useState(3)
  const [ticks, setTicks] = useState<boolean[]>([true, false, false])
  const brief = sel === 0
    ? { t: 'Practice: trees', o: 'Four past-paper questions on AVL trees and heaps', c: ['8 min', 'Hints on', 'Untimed'], p: ['AVL rotations', 'Heaps'] }
    : sel === 6
      ? { t: 'Technical round', o: 'Design a rate limiter out loud', c: ['15 min', 'Voice', 'Interrupts'], p: ['Trade-offs', 'Edge cases'] }
      : { t: 'Online assessment mock', o: 'Five questions, timed, the way the real OA runs', c: ['20 min', 'Timed', 'No hints'], p: ['Arrays', 'Hashing', 'Heaps'] }
  return (
    <div className="page">
      <In i={0} className="row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="k">Destination · online assessment, 14 Dec</span>
          <h1 className="d2">12 days out. Four rehearsals planned.</h1>
        </div>
        <div className="row" style={{ ['--g' as string]: '12px' }}><Ring v={61} size={64} /><span className="c" style={{ maxWidth: 150 }}>Likely score if it were today</span></div>
      </In>
      <In i={1} className="ar-runway" style={{ marginTop: 36 }}>
        {days.map((d, i) => (
          <div key={i}>
            <span className={i === 12 ? 'h3' : 'c'}>{d}</span>
            {slots[i] && <button className="ar-slot" data-on={i === sel ? '' : undefined} onClick={() => setSel(i)}>{slots[i]}</button>}
            {i === 12 && <span className="ar-slot ghost-slot">The real one</span>}
          </div>
        ))}
      </In>
      <div style={{ display: 'grid', gridTemplateColumns: '1.3fr 1fr', gap: 40, marginTop: 40 }}>
        <In i={2} className="card up" style={{ padding: 32 }} key={sel}>
          <div className="col ar-swap" style={{ ['--g' as string]: '14px' }}>
            <span className="k">Briefing · {days[sel]}</span>
            <h2 className="h1">{brief.t}</h2>
            <p className="b soft">{brief.o}</p>
            <div className="row" style={{ ['--g' as string]: '6px' }}>{brief.c.map((c) => <span key={c} className="chip" style={{ height: 26, background: 'var(--w-4)' }}>{c}</span>)}</div>
            <div className="row" style={{ ['--g' as string]: '8px', marginTop: 8 }}><span className="c">Proves</span>{brief.p.map((p) => <span key={p} className="chip line">{p}</span>)}</div>
            <div className="row" style={{ marginTop: 12 }}><button className="btn pri lg">Start the rehearsal</button><button className="btn txt">Move to another day</button></div>
          </div>
        </In>
        <In i={3} className="col" style={{ ['--g' as string]: '0px' }}>
          <span className="k" style={{ marginBottom: 8 }}>Before you start</span>
          {['A quiet room for 20 minutes', 'Headphones, so Plux doesn’t hear itself', 'Paper for working, like the real OA'].map((t, i) => (
            <button key={t} className="ar-check" onClick={() => setTicks((x) => x.map((v, j) => (j === i ? !v : v)))} style={{ textAlign: 'start' }}>
              <span className="ar-box" data-on={ticks[i] ? '' : undefined}>{ticks[i] ? '✓' : ''}</span><span className="s">{t}</span>
            </button>
          ))}
          <p className="c" style={{ marginTop: 20 }}>Last rehearsal: OA mock on arrays, 4 of 5 right, 9 days ago.</p>
        </In>
      </div>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Mocks are placed before the real date (MOCK-01). The runway makes “am I on track?” visible without a number.</Pin>
    </div>
  )
}

/* 3 ─ Stage: a script rack on the left, the chosen scene lit on stage, and how hard to play it. */
function Stage() {
  const [pick, setPick] = useState(0)
  const [depth, setDepth] = useState(1)
  const r = ROOMS[pick]!
  const DEPTH = [
    { t: 'Read-through', d: 'Text, untimed, Plux tells you what it’s looking for' },
    { t: 'Rehearsal', d: 'Voice, gentle follow-ups, feedback after' },
    { t: 'Full dress', d: 'Voice, timed, interruptions, graded three times' },
  ]
  return (
    <div className="page" style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: 40, alignItems: 'start' }}>
      <In i={0} className="col" style={{ ['--g' as string]: '8px', position: 'sticky', top: 96 }}>
        <span className="k" style={{ marginBottom: 8 }}>Scripts</span>
        {ROOMS.map((x, i) => (
          <button key={x.id} className="ar-script" data-on={i === pick ? '' : undefined} onClick={() => setPick(i)}>
            <span className="h3">{x.title}</span>
            <span className="c">You · {x.id === 'pitch' ? 'founder' : x.id === 'prof' ? 'student' : 'candidate'} &nbsp;·&nbsp; {x.mins} min</span>
          </button>
        ))}
      </In>
      <In i={1} className="ar-stage">
        <div className="ar-floor" />
        <div key={r.id} className="col ar-swap" style={{ position: 'relative', alignItems: 'center', ['--g' as string]: '16px', maxWidth: 620 }}>
          <span className="ar-breathe" style={{ display: 'inline-block' }}><Plux size={120} /></span>
          <span className="k">Plux plays · {r.long}</span>
          <h1 className="d2">{r.title}</h1>
          <p className="b soft">{r.brief}</p>
        </div>
        <div className="col" style={{ position: 'relative', alignItems: 'center', ['--g' as string]: '14px', marginTop: 32 }}>
          <div className="ar-seg" role="radiogroup" aria-label="How hard">
            {DEPTH.map((d, i) => <button key={d.t} role="radio" aria-checked={i === depth} data-on={i === depth ? '' : undefined} onClick={() => setDepth(i)}>{d.t}</button>)}
          </div>
          <span className="c">{DEPTH[depth]!.d}</span>
          <button className="btn pri lg" style={{ marginTop: 8 }}>Curtain up</button>
        </div>
      </In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Difficulty is how deep you rehearse, a theatre word everyone gets: read-through, rehearsal, full dress.</Pin>
    </div>
  )
}

/* 4 ─ Prove: start from the card you want proof for; the rooms that can prove it fan out from it. */
function Prove() {
  const HAND = [
    { t: 'Edge cases', s: 'shaky' as const, n: 1, rooms: [['Technical round', 'Redis goes down. What happens?', '15 min'], ['Seed pitch', 'What if your one customer leaves?', '12 turns'], ['Practice: trees', 'Delete from an empty heap', '8 min']] },
    { t: 'Trade-offs', s: 'shaky' as const, n: 2, rooms: [['Technical round', 'A bucket or a sliding window?', '15 min'], ['Project viva', 'Why WebSockets and not polling?', '10 min'], ['Meet a professor', 'Pick one project, say why', '10 min']] },
    { t: 'AVL rotations', s: 'fading' as const, n: 2, rooms: [['Practice: trees', 'Four past-paper rotations', '8 min'], ['OA mock', 'One rotation, timed', '20 min'], ['Technical round', 'When is a tree the wrong choice?', '15 min']] },
    { t: 'Heaps', s: 'progress' as const, n: 1, rooms: [['Practice: trees', 'Build a heap from n keys', '8 min'], ['OA mock', 'Top-k with a heap, timed', '20 min'], ['Technical round', 'A priority queue for jobs', '15 min']] },
    { t: 'Clarity', s: 'proven' as const, n: 3, rooms: [['Seed pitch', 'Two minutes, no slides', '12 turns'], ['Project viva', 'Explain it to a first-year', '10 min'], ['Meet a professor', 'Your ask in one sentence', '10 min']] },
  ]
  const [pick, setPick] = useState(0)
  const h = HAND[pick]!
  return (
    <div className="page">
      <In i={0} className="col" style={{ ['--g' as string]: '6px' }}>
        <span className="k">Arena</span>
        <h1 className="d2">What do you want to prove?</h1>
        <p className="b soft">Weakest first. Pick a card and the rooms that can prove it come up.</p>
      </In>
      <In i={1} className="ar-hand" style={{ marginTop: 36, minHeight: 250 }}>
        {HAND.map((c, i) => (
          <button key={c.t} data-on={i === pick ? '' : undefined} onClick={() => setPick(i)} aria-pressed={i === pick}>
            <Tile t={c.t} s={c.s} n={c.n} w={150} />
          </button>
        ))}
      </In>
      <div key={pick} className="ar-fan" style={{ marginTop: 32 }}>
        {h.rooms.map(([room, q, m], i) => (
          <In key={room} i={i} className="card" style={{ padding: 24, background: i === 0 ? 'var(--w-3)' : 'var(--w-2)' }}>
            <div className="col" style={{ ['--g' as string]: '10px' }}>
              <span className="row between"><span className="k">{i === 0 ? 'Best proof' : 'Also proves it'}</span><span className="c">{m}</span></span>
              <span className="h2">{room}</span>
              <p className="s soft">“{q}”</p>
              <div className="row" style={{ marginTop: 8 }}>{i === 0 ? <button className="btn pri">Go</button> : <button className="btn sec sm">Go</button>}</div>
            </div>
          </In>
        ))}
      </div>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Arena speaks the app’s currency: proof for a card. Format (interview, mock, pitch) becomes secondary.</Pin>
    </div>
  )
}

export const arenaHome: Screen = {
  id: 'arena-home',
  label: 'Arena home',
  tab: 'Arena',
  variants: [
    { name: 'Pre-match', axis: 'choose by who you face: your stats against theirs', render: () => <PreMatch /> },
    { name: 'Briefing', axis: 'choose by date: rehearsals on a runway to the real OA', render: () => <Briefing /> },
    { name: 'Stage', axis: 'choose a scene and how deep to rehearse it', render: () => <Stage /> },
    { name: 'Prove', axis: 'choose by the card you want proof for', render: () => <Prove /> },
  ],
}
