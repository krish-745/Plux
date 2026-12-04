/*
 * Arena home, round 3. The direction is Pre-match: a match you choose to play before something counts. Five ways to
 * stage that match. Every one carries the whole /mvp Arena: the goal's Up next mock with its rules, rooms picked for
 * the goal (first, also, and the rest on request), Mock this paper, the Studio shelf (Game, Sheet, Canvas, Pad, Talk),
 * the ghost, past results with their status, the solo rate, and what the last run changed. Every room opens and plays.
 *   Pre-match  you and the opponent in two corners      Fight card  the night's card: main event, undercard, camp
 *   Season     a ladder of matches toward the real date   Lobby      modes, a queue and a loadout
 *   Rival      your own best as the opponent in every room
 */
import { useState, type ReactNode } from 'react'
import { In, Plux, Ring, type Screen } from '../kit'
import { ROOMS, type Room } from '../fixtures/arena'
import { resetArena } from './arena-store'
import { Changed, GoalSwitch, Pages, countsAs, kindOf, useLobby, type Lobby, type Nav } from './arena-lobby'
import './arena.css'

const Pips = ({ n, of = 4 }: { n: number; of?: number }) => (
  <span className="ar3-pips">{Array.from({ length: of }, (_, i) => <i key={i} data-on={i < n ? '' : undefined} />)}</span>
)
const YOU: [string, number][] = [['Problem solving', 3], ['Trade-offs', 2], ['Clarity', 3], ['Edge cases', 1]]

function Shelf({ L, nav, look = 'tiles' }: { L: Lobby; nav: Nav; look?: 'tiles' | 'rack' }) {
  return (
    <div className={look === 'rack' ? 'ar3-rack' : 'ar3-shelf'}>
      {L.studio.map((r, i) => (
        <In key={r.id} i={i}>
          <button className="ar3-ws" onClick={() => nav.open(r.id)}>
            <span className="ar3-glyph">{r.g}</span>
            <b className="h3">{kindOf(r.id)}</b>
            <span className="c">{r.id === 'sprint' && L.ghost != null ? `Ghost ${L.ghost} · ` : ''}{r.title}</span>
          </button>
        </In>
      ))}
    </div>
  )
}
function Record({ L, nav, max = 6 }: { L: Lobby; nav: Nav; max?: number }) {
  return (
    <div className="ar3-record">
      {L.results.slice(0, max).map((r) => (
        <button key={r.id} className="ar3-res" data-st={r.status} onClick={() => nav.report(r)}>
          <span className="s">{r.title}</span>
          <span className="c">{r.when} · {r.status}</span>
        </button>
      ))}
    </div>
  )
}
const Foot = ({ L }: { L: Lobby }) => (
  <div className="row c" style={{ marginTop: 40 }}>
    <span>Solved alone {L.solo.alone} of {L.solo.tried} practice tries</span><span>·</span>
    <span>Interviews count as practice until graders agree with people</span><span className="grow" />
    <button className="btn txt" onClick={resetArena}>Reset sample data</button>
  </div>
)

/* 1 ─ Pre-match ─────────────────────────────────────────────────────────── */
function PreMatchHome({ L, nav }: { L: Lobby; nav: Nav }) {
  const roster = [L.next, ...L.first, ...L.also]
  const [pick, setPick] = useState<string | null>(null)
  const [more, setMore] = useState(false)
  const r = (pick && ROOMS[pick]) || roster[0]!
  return (
    <div className="page">
      <In className="row between" style={{ alignItems: 'flex-end', marginBottom: 20 }}>
        <h1 className="d2">Who do you want to face?</h1>
        <GoalSwitch />
      </In>
      <Changed />
      <In i={1} className="ar-vs">
        <div className="ar-corner">
          <div className="row" style={{ ['--g' as string]: '14px' }}><span className="ar3-you" style={{ width: 64, height: 64 }}>You</span><div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">{L.goalT.t}</span><span className="c">From your last graded rounds</span></div></div>
          <div className="col" style={{ ['--g' as string]: '12px', marginTop: 12 }}>{YOU.map(([k, v]) => <div key={k} className="ar-stat"><span className="s">{k}</span><Pips n={v} /><span className="c num">{v}/4</span></div>)}</div>
          <div className="row c" style={{ marginTop: 'auto' }}><span>Solo {L.solo.alone}/{L.solo.tried}</span><span>·</span><span>Sprint ghost {L.ghost ?? 'none yet'}</span></div>
        </div>
        <div className="ar-vs-mid">vs</div>
        <div className="ar-corner them" key={r.id}>
          <div className="row ar-swap" style={{ ['--g' as string]: '14px' }}><span className="ar3-face"><Plux size={64} /><b>{r.g}</b></span><div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">{r.title}</span><span className="c">{r.who}</span></div></div>
          <div className="col ar-swap" style={{ ['--g' as string]: '12px', marginTop: 12 }}>{r.style.map(([k, v]) => <div key={k} className="ar-stat"><span className="s">{k}</span><Pips n={v} /><span className="c num">{v}/4</span></div>)}</div>
          <p className="s soft ar-swap">{r.brief}</p>
          <div className="row wrap ar-swap" style={{ ['--g' as string]: '6px' }}>{r.chips.map((c) => <span key={c} className="tag">{c}</span>)}{r.id === L.next.id && <span className="tag">{L.upcoming.days} days before {L.upcoming.t}, {L.upcoming.when}</span>}</div>
          <div className="row ar-swap" style={{ marginTop: 'auto' }}><button className="btn pri lg" onClick={() => nav.open(r.id)}>Enter · {r.mins} min</button><span className="c">{countsAs(r.id)}</span></div>
        </div>
      </In>
      <In i={2} className="ar-roster ar3-roster" style={{ marginTop: 14 }}>
        {[...roster, ...(more ? L.ask : [])].map((x, i) => (
          <button key={x.id} className="ar-face" data-on={x.id === r.id ? '' : undefined} onClick={() => setPick(x.id)}>
            <span className="row" style={{ ['--g' as string]: '10px' }}><span className="ar3-glyph sm">{x.g}</span><span className="h3">{x.title}</span></span>
            <span className="c">{i === 0 ? 'Up next' : i <= L.first.length ? 'Picked for you' : i < roster.length ? (x.id === 'osmid' ? 'Mock this paper' : 'Also offered') : 'On request'} · {x.mins} min</span>
          </button>
        ))}
        <button className="ar-face ar3-more" onClick={() => setMore(!more)}>{more ? 'Fewer' : `${L.ask.length} more on request`}</button>
      </In>
      <In i={3} className="ar3-two" style={{ marginTop: 48 }}>
        <section className="col" style={{ ['--g' as string]: '14px' }}><h2 className="h2">Training: the Studio</h2><Shelf L={L} nav={nav} /></section>
        <section className="col" style={{ ['--g' as string]: '14px' }}><h2 className="h2">Your record</h2><Record L={L} nav={nav} max={5} /></section>
      </In>
      <Foot L={L} />
    </div>
  )
}

/* 2 ─ Fight card ────────────────────────────────────────────────────────── */
function Bout({ r, tier, nav }: { r: Room; tier: string; nav: Nav }) {
  return (
    <button className="ar3-bout" onClick={() => nav.open(r.id)}>
      <span className="ar3-you sm">You</span><span className="c">vs</span><span className="ar3-face sm"><Plux size={32} /><b>{r.g}</b></span>
      <span className="col grow" style={{ ['--g' as string]: '2px', textAlign: 'start' }}><span className="h3">{r.title}</span><span className="c">{tier} · {r.mins} min · {countsAs(r.id)}</span></span>
      <span className="btn sec sm">Play</span>
    </button>
  )
}
function FightCard({ L, nav }: { L: Lobby; nav: Nav }) {
  const [more, setMore] = useState(false)
  return (
    <div className="page">
      <In className="row between" style={{ marginBottom: 20 }}><GoalSwitch /><span className="c">{L.upcoming.t} · {L.upcoming.when}</span></In>
      <Changed />
      <div className="ar3-card">
        <In i={1} className="ar3-main">
          <span className="c">Main event · {L.upcoming.days} days before the real one</span>
          <div className="ar3-poster">
            <div className="col" style={{ alignItems: 'center' }}><span className="ar3-you" style={{ width: 120, height: 120, fontSize: 24 }}>You</span><span className="h3">{L.goalT.t}</span></div>
            <span className="d1 faint">vs</span>
            <div className="col" style={{ alignItems: 'center' }}><span className="ar3-face lg"><Plux size={120} /><b>{L.next.g}</b></span><span className="h3">{L.next.title}</span></div>
          </div>
          <p className="b soft" style={{ textAlign: 'center' }}>{L.next.brief}</p>
          <div className="row wrap" style={{ justifyContent: 'center', ['--g' as string]: '6px' }}>{L.next.chips.map((c) => <span key={c} className="tag">{c}</span>)}</div>
          <button className="btn pri lg" style={{ alignSelf: 'center' }} onClick={() => nav.open(L.next.id)}>Step in · {L.next.mins} min</button>
        </In>
        <In i={2} className="col" style={{ ['--g' as string]: '8px' }}>
          <h2 className="h2">The card</h2>
          {L.first.map((r) => <Bout key={r.id} r={r} nav={nav} tier="Co-main, picked for you" />)}
          {L.also.map((r) => <Bout key={r.id} r={r} nav={nav} tier={r.id === 'osmid' ? 'Mock this paper' : 'Undercard'} />)}
          {more && L.ask.map((r) => <Bout key={r.id} r={r} nav={nav} tier="On request" />)}
          <button className="btn txt" style={{ alignSelf: 'flex-start' }} onClick={() => setMore(!more)}>{more ? 'Hide the others' : `${L.ask.length} more on request`}</button>
        </In>
      </div>
      <In i={3} className="ar3-two" style={{ marginTop: 48 }}>
        <section className="col" style={{ ['--g' as string]: '14px' }}><h2 className="h2">Training camp</h2><Shelf L={L} nav={nav} look="rack" /></section>
        <section className="col" style={{ ['--g' as string]: '14px' }}><h2 className="h2">Record</h2><Record L={L} nav={nav} /></section>
      </In>
      <Foot L={L} />
    </div>
  )
}

/* 3 ─ Season: matches on a ladder to the real date ──────────────────────── */
function Season({ L, nav }: { L: Lobby; nav: Nav }) {
  const ahead = [L.next, ...L.first, ...L.also]
  const [sel, setSel] = useState<string | null>(null)
  const [more, setMore] = useState(false)
  const r = (sel && ROOMS[sel]) || ahead[0]!
  const past = L.results.slice(0, 3).reverse()
  return (
    <div className="page">
      <In className="row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}><h1 className="d2">{L.upcoming.days} days to {L.upcoming.t.split(' (')[0]}</h1><span className="c">{ahead.length} matches before it. Played ones sit behind you.</span></div>
        <GoalSwitch />
      </In>
      <Changed />
      <In i={1} className="ar3-ladder">
        {past.map((p) => <button key={p.id} className="ar3-rung-m done" onClick={() => nav.report(p)}><span className="c">{p.when}</span><span className="s">{p.title}</span><span className="c">{p.status}</span></button>)}
        <span className="ar3-now">Today</span>
        {ahead.map((a, i) => <button key={a.id} className="ar3-rung-m" data-on={a.id === r.id ? '' : undefined} onClick={() => setSel(a.id)}><span className="c">Match {i + 1}</span><span className="s">{a.title}</span><span className="c">{a.mins} min</span></button>)}
        <span className="ar3-rung-m final"><span className="c">{L.upcoming.when}</span><span className="s">The real one</span></span>
      </In>
      <div className="ar3-two" style={{ marginTop: 32 }}>
        <In i={2} key={r.id} className="card up col" style={{ ['--g' as string]: '14px', padding: 32 }}>
          <div className="row" style={{ ['--g' as string]: '14px' }}><span className="ar3-face"><Plux size={56} /><b>{r.g}</b></span><div className="col" style={{ ['--g' as string]: '2px' }}><span className="h1">{r.title}</span><span className="c">{r.who}</span></div></div>
          <p className="b soft">{r.brief}</p>
          <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{r.chips.map((c) => <span key={c} className="tag">{c}</span>)}</div>
          <div className="row"><button className="btn pri lg" onClick={() => nav.open(r.id)}>Play match</button><span className="c">{countsAs(r.id)}</span></div>
        </In>
        <In i={3} className="col" style={{ ['--g' as string]: '14px' }}>
          <h2 className="h2">Side quests</h2>
          <Shelf L={L} nav={nav} look="rack" />
          <button className="btn txt" style={{ alignSelf: 'flex-start' }} onClick={() => setMore(!more)}>{more ? 'Hide friendlies' : `Friendlies on request (${L.ask.length})`}</button>
          {more && <div className="row wrap">{L.ask.map((a) => <button key={a.id} className="chip" onClick={() => nav.open(a.id)}>{a.title}</button>)}</div>}
        </In>
      </div>
      <Foot L={L} />
    </div>
  )
}

/* 4 ─ Lobby: modes, a queue and a loadout ───────────────────────────────── */
const MODES = [
  { id: 'ranked', t: 'Ranked', s: 'Counts as proof. Marked by code.', test: (id: string) => countsAs(id) === 'Counts as proof' },
  { id: 'scrim', t: 'Scrims', s: 'Interviews and practice. Capped until graders agree.', test: (id: string) => countsAs(id).startsWith('Practice') || countsAs(id) === 'Practised' },
  { id: 'arcade', t: 'Arcade', s: 'Games and fixtures. Not validated yet.', test: (id: string) => countsAs(id) === 'Fixture' },
]
function LobbyHome({ L, nav }: { L: Lobby; nav: Nav }) {
  const [mode, setMode] = useState('ranked')
  const all = Array.from(new Map([L.next, ...L.first, ...L.also, ...L.studio, ...L.ask].map((r) => [r.id, r])).values())
  const list = all.filter((x) => MODES.find((m) => m.id === mode)!.test(x.id))
  const [sel, setSel] = useState<string | null>(null)
  const r = ROOMS[sel && list.some((x) => x.id === sel) ? sel : list[0]?.id ?? L.next.id]!
  const [voice, setVoice] = useState(true)
  const tier = (id: string) => (id === L.next.id ? 'Up next' : L.first.some((x) => x.id === id) ? 'Picked for you' : L.also.some((x) => x.id === id) ? 'Also offered' : L.studio.some((x) => x.id === id) ? 'Studio' : 'On request')
  return (
    <div className="page" style={{ maxWidth: 1320 }}>
      <In className="row between" style={{ marginBottom: 20 }}><GoalSwitch /><span className="c">Up next: {L.next.title}, {L.upcoming.days} days before {L.upcoming.when}</span></In>
      <Changed />
      <div className="ar3-lobby">
        <In i={1} className="col" style={{ ['--g' as string]: '6px' }}>
          {MODES.map((m) => <button key={m.id} className="ar3-mode" data-on={m.id === mode ? '' : undefined} onClick={() => { setMode(m.id); setSel(null) }}><b className="h2">{m.t}</b><span className="c">{m.s}</span><span className="c num">{all.filter((x) => m.test(x.id)).length} rooms</span></button>)}
        </In>
        <In i={2} className="col" style={{ ['--g' as string]: '14px' }}>
          <div className="ar3-queue" key={r.id}>
            <span className="ar3-face lg"><Plux size={104} /><b>{r.g}</b></span>
            <span className="d2" style={{ textAlign: 'center' }}>{r.title}</span>
            <span className="c">{tier(r.id)} · {r.who}</span>
            <p className="s soft" style={{ textAlign: 'center', maxWidth: 440 }}>{r.brief}</p>
            <div className="row wrap" style={{ justifyContent: 'center', ['--g' as string]: '6px' }}>
              <span className="chip line">Notebook {r.flow === 'mock' ? 'closed' : 'open'}</span>
              {r.flow === 'interview' && <button className="chip" data-on={voice ? '' : undefined} onClick={() => setVoice(!voice)}>{voice ? 'Voice' : 'Text'}</button>}
              <span className="chip line">Hints {r.flow === 'practice' ? 'free' : 'off'}</span>
            </div>
            <button className="btn pri lg" onClick={() => nav.open(r.id)}>Play · {r.mins} min</button>
          </div>
          <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{list.map((x) => <button key={x.id} className="chip" data-on={x.id === r.id ? '' : undefined} onClick={() => setSel(x.id)}>{x.title}</button>)}</div>
        </In>
        <In i={3} className="col" style={{ ['--g' as string]: '16px' }}>
          <div className="card col" style={{ ['--g' as string]: '10px' }}>
            <div className="row"><span className="ar3-you sm">You</span><span className="h3">{L.goalT.t}</span></div>
            <div className="row" style={{ ['--g' as string]: '16px' }}><Ring v={Math.round((L.solo.alone / L.solo.tried) * 100)} size={56} /><span className="c">Solved alone {L.solo.alone} of {L.solo.tried}</span></div>
            <span className="s">Sprint ghost: {L.ghost ?? 'none yet'}</span>
          </div>
          <span className="h3">Match history</span>
          <Record L={L} nav={nav} max={5} />
        </In>
      </div>
      <Foot L={L} />
    </div>
  )
}

/* 5 ─ Rival: your own best is the opponent ─────────────────────────────── */
function Rival({ L, nav }: { L: Lobby; nav: Nav }) {
  const [more, setMore] = useState(false)
  const base = [L.next, ...L.first, ...L.also]
  const rooms = [...base, ...L.studio.filter((s) => !base.some((x) => x.id === s.id)), ...(more ? L.ask.filter((a) => !L.studio.some((s) => s.id === a.id)) : [])]
  const last = (id: string) => L.results.find((r) => r.room === id)
  return (
    <div className="page">
      <In className="row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '6px' }}><h1 className="d2">Beat the last you.</h1><span className="c">Every room’s opponent is your own last result there. Nobody else’s scores, ever.</span></div>
        <GoalSwitch />
      </In>
      <Changed />
      <div className="ar3-rivals">
        {rooms.map((r, i) => {
          const b = last(r.id)
          return (
            <In key={r.id} i={i % 6}>
              <button className="ar3-rival" data-main={i === 0 ? '' : undefined} onClick={() => nav.open(r.id)}>
                <div className="row between"><span className="ar3-glyph">{r.g}</span><span className="c">{i === 0 ? `Up next · ${L.upcoming.days} days` : kindOf(r.id)}</span></div>
                <span className="h2">{r.title}</span>
                <div className="ar3-h2h">
                  <span className="col" style={{ ['--g' as string]: '2px' }}><span className="c">Last you</span><span className="s">{r.id === 'sprint' && L.ghost != null ? `Ghost ${L.ghost}` : b ? b.headline.split('.')[0] : 'No run yet'}</span></span>
                  <span className="c">vs</span>
                  <span className="col" style={{ ['--g' as string]: '2px', textAlign: 'end' }}><span className="c">Today’s you</span><span className="s">?</span></span>
                </div>
                <span className="c">{countsAs(r.id)} · {r.mins} min</span>
              </button>
            </In>
          )
        })}
      </div>
      <button className="btn txt" style={{ marginTop: 12 }} onClick={() => setMore(!more)}>{more ? 'Hide the others' : `${L.ask.length} more on request`}</button>
      <In i={4} className="col" style={{ ['--g' as string]: '14px', marginTop: 32 }}><h2 className="h2">Every result</h2><Record L={L} nav={nav} max={8} /></In>
      <Foot L={L} />
    </div>
  )
}

function Home({ V }: { V: (p: { L: Lobby; nav: Nav }) => ReactNode }) {
  const L = useLobby()
  return <Pages home={(nav) => <V L={L} nav={nav} />} />
}

export const arenaHome: Screen = {
  id: 'arena-home',
  label: 'Arena · Home',
  tab: 'Arena',
  variants: [
    { name: 'Pre-match', axis: 'you and the opponent in two corners; the roster swaps the far corner', render: () => <Home V={PreMatchHome} /> },
    { name: 'Fight card', axis: 'tonight’s card: the main event, the undercard, the training camp, the record', render: () => <Home V={FightCard} /> },
    { name: 'Season', axis: 'a ladder of matches to the real date; played ones sit behind you', render: () => <Home V={Season} /> },
    { name: 'Lobby', axis: 'game lobby: modes by what counts, a queue card with a loadout, your profile', render: () => <Home V={LobbyHome} /> },
    { name: 'Rival', axis: 'your own last result is the opponent in every room', render: () => <Home V={Rival} /> },
  ],
}
