/*
 * Arena report, round 3. Four ways to hand a result back, each across every room type the student has a result for
 * (interview, timed mock, sprint, market-making, customer interview, and any run played this session): the tabs
 * along the top are the sub-pages. Shared rules in all four: status said plainly (proof, practised, capped, split,
 * fixture), three gradings with splits not counted, Save only on wrong or flagged, what changed, one next step.
 *   Replay    the session as a line you scrub; each moment opens what happened and a stronger version
 *   Card      STU-05 strict: checks pinned to the place on the artefact they refer to
 *   Redline   the artefact itself, marked up like a teacher's pen
 *   Next rep  retry the weakest moment first, then see the rest
 */
import { useState, type ReactNode } from 'react'
import { In, type Screen } from '../kit'
import { ASKS, BETTER, CRITERIA, FACTS, MOCK, SCRIPT_LINES, TURNS, agreed, fairAfter, type Flow, type Result } from '../fixtures/arena'
import { saveToNotebook, useArena } from './arena-store'
import './arena.css'

const TABS: [Flow, string][] = [['interview', 'Interview'], ['mock', 'Timed mock'], ['sprint', 'Sprint'], ['market', 'Market-making'], ['customer', 'Customer'], ['practice', 'Practice'], ['quant', 'Quant test'], ['sheet', 'Sheet'], ['canvas', 'Canvas'], ['pad', 'Pad']]

function Tabs({ children }: { children: (r: Result) => ReactNode }) {
  const { results } = useArena()
  const have = TABS.filter(([f]) => results.some((r) => r.flow === f))
  const [tab, setTab] = useState<Flow>(have[0]![0])
  const r = results.find((x) => x.flow === tab) ?? results[0]!
  return (
    <div className="page" style={{ maxWidth: 1240 }}>
      <In className="ar3-tabs">
        {have.map(([f, t]) => <button key={f} className="chip" data-on={tab === f ? '' : undefined} onClick={() => setTab(f)}>{t}</button>)}
      </In>
      <div key={r.id}>{children(r)}</div>
    </div>
  )
}

function Head({ r }: { r: Result }) {
  return (
    <In className="col" style={{ ['--g' as string]: '10px', marginBottom: 28 }}>
      <span className="row" style={{ ['--g' as string]: '8px' }}><span className="tag">{r.status}</span><span className="c">{r.title} · {r.when}</span></span>
      <h1 className="d2" style={{ maxWidth: 860 }}>{r.headline}</h1>
    </In>
  )
}

/** What changed, Save on wrong and flagged, one next step: the end of every report */
function Aftermath({ r }: { r: Result }) {
  const { saved } = useArena()
  const all = !!r.saveable?.every((s) => saved.includes(s.id))
  return (
    <In i={4} className="ar3-after">
      <div className="col" style={{ ['--g' as string]: '6px' }}><span className="h3">What changed</span>{r.changed.map((c) => <span key={c} className="s soft">{c}</span>)}</div>
      {r.saveable?.length ? <div className="col" style={{ ['--g' as string]: '6px' }}><span className="h3">Keep</span><span className="s soft">{r.saveable.length} wrong or flagged</span><button className="btn sec sm" style={{ alignSelf: 'flex-start' }} disabled={all} onClick={() => saveToNotebook(r.saveable!.map((s) => s.id))}>{all ? 'In your notebook' : 'Save to notebook'}</button></div> : <div className="col" style={{ ['--g' as string]: '6px' }}><span className="h3">Keep</span><span className="s soft">Nothing wrong to keep. Mocks offer Save only on wrong or flagged answers.</span></div>}
      <div className="col" style={{ ['--g' as string]: '6px' }}><span className="h3">Next</span><span className="s">{r.next}</span></div>
    </In>
  )
}

/* ── per-type visual of the session (used by Replay) ── */
function Track({ r, at, set }: { r: Result; at: number; set: (i: number) => void }) {
  const bars = Array.from({ length: 96 }, (_, i) => 18 + Math.abs(Math.sin(i * 1.7) * 60 + Math.cos(i * 0.6) * 20))
  return (
    <div className="ar3-track">
      {r.flow === 'interview' && <div className="ar3-wave">{bars.map((h, i) => <i key={i} style={{ height: `${h}%` }} data-you={Math.floor(i / 12) % 2 ? '' : undefined} />)}</div>}
      {r.flow === 'sprint' && <div className="ar3-strip big">{Array.from({ length: 80 }, (_, i) => <i key={i} data-s={i > 60 ? '' : (i * 7) % 11 === 0 ? 'no' : 'ok'} />)}</div>}
      {r.flow === 'market' && (
        <svg className="ar3-chart" viewBox="0 0 400 100" preserveAspectRatio="none" aria-label="Fair value against your quote mid">
          <polyline points={[0, 1, 2, 3].map((k) => `${k * 120 + 20},${100 - fairAfter(k) * 5}`).join(' ')} fill="none" stroke="var(--w-text)" strokeWidth="2" vectorEffect="non-scaling-stroke" />
          <polyline points={[10.5, 12, 12, 13].map((m, k) => `${k * 120 + 20},${100 - m * 5}`).join(' ')} fill="none" stroke="var(--w-faint)" strokeWidth="2" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
        </svg>
      )}
      {!['interview', 'sprint', 'market'].includes(r.flow) && <div className="ar3-steps">{r.moments.map((m, i) => <i key={i} data-ok={m.ok ? '' : undefined} />)}</div>}
      {r.moments.map((m, i) => (
        <button key={i} className="ar3-pin" data-on={at === i ? '' : undefined} data-ok={m.ok ? '' : undefined} style={{ left: `${m.at * 100}%` }} onClick={() => set(i)}><b>{m.ok ? '✓' : '!'}</b></button>
      ))}
      {r.flow === 'market' && <span className="c ar3-legend">Solid: fair value · Dashed: your mid</span>}
    </div>
  )
}

/* 1 ─ Replay ─ */
function Replay({ r }: { r: Result }) {
  const firstBad = Math.max(0, r.moments.findIndex((m) => !m.ok))
  const [at, setAt] = useState(firstBad)
  const m = r.moments[at]
  const crit = r.flow === 'interview' ? CRITERIA.find((c) => c.at === Math.round(m!.at * 4 - 0.5)) : null
  return (
    <>
      <Head r={r} />
      <In i={1}><Track r={r} at={at} set={setAt} /></In>
      {m && (
        <In i={2} key={at} className="ar3-two" style={{ marginTop: 24 }}>
          <div className="card col" style={{ ['--g' as string]: '10px' }}>
            <span className="c">Moment {at + 1} of {r.moments.length} · {m.ok ? 'went well' : 'to fix'}</span>
            <span className="h2">{m.label}</span>
            {r.flow === 'interview' && crit && <><span className="c">You said</span><p className="b">“{TURNS[crit.at]?.you || crit.quote}”</p><span className="c">Graded {crit.grades.join(', ')} · {agreed(crit.grades) ? 'graders agree' : 'graders split, not counted'}</span></>}
            {r.flow !== 'interview' && m.detail && <p className="b soft">{m.detail}</p>}
            <div className="row"><button className="btn sec sm" disabled={at === 0} onClick={() => setAt(at - 1)}>Previous</button><button className="btn sec sm" disabled={at === r.moments.length - 1} onClick={() => setAt(at + 1)}>Next moment</button>{r.flow === 'interview' && <button className="btn txt">▶ Hear your line</button>}</div>
          </div>
          <div className="card up col" style={{ ['--g' as string]: '10px' }}>
            <span className="h3">{m.ok ? 'Why it worked' : 'A stronger version'}</span>
            <p className="b">{r.flow === 'interview' && crit ? (BETTER[crit.at] ?? crit.why) : m.ok ? 'Keep doing this.' : m.detail ?? r.next}</p>
            {r.flow === 'interview' && <span className="c">Audio replay needs timestamps from the voice pipeline; this wireframe plays the transcript.</span>}
          </div>
        </In>
      )}
      <Aftermath r={r} />
    </>
  )
}

/* 2 ─ Card: checks pinned to places on the artefact ─ */
function Artefact({ r, hot }: { r: Result; hot: string | null }) {
  const places = Array.from(new Set(r.checks.map((c) => c.where)))
  return (
    <div className="ar3-artefact">
      <span className="c">{r.flow === 'interview' ? 'Transcript' : r.flow === 'mock' || r.flow === 'quant' ? 'Answer sheet' : r.flow === 'market' ? 'Trading screen' : r.flow === 'customer' ? 'Interview notes' : 'Your work'}</span>
      {places.map((p) => {
        const cs = r.checks.filter((c) => c.where === p)
        return <div key={p} className="ar3-place" data-hot={cs.some((c) => c.id === hot) ? '' : undefined} data-bad={cs.some((c) => !c.pass) ? '' : undefined}><span className="s">{p}</span><span className="line-ph" style={{ width: '70%' }} /><span className="line-ph" style={{ width: '45%' }} /></div>
      })}
    </div>
  )
}
function Card({ r }: { r: Result }) {
  const [hot, setHot] = useState<string | null>(r.checks.find((c) => !c.pass)?.id ?? null)
  return (
    <>
      <Head r={r} />
      <div className="ar3-cardgrid">
        <In i={1}><Artefact r={r} hot={hot} /></In>
        <In i={2} className="col" style={{ ['--g' as string]: '18px' }}>
          <div className="col" style={{ ['--g' as string]: '6px' }}>
            <span className="h3">What code checked</span>
            {r.checks.map((c) => <button key={c.id} className="ar3-check" data-on={hot === c.id ? '' : undefined} onMouseEnter={() => setHot(c.id)} onClick={() => setHot(c.id)}><i className="ar3-tick" data-on={c.pass ? '' : undefined} /><span className="grow s" style={{ textAlign: 'start' }}>{c.label}</span><span className="c">{c.where}</span></button>)}
          </div>
          <div className="col" style={{ ['--g' as string]: '6px' }}>
            <span className="h3">What the rubric said</span>
            {r.rubric ? r.rubric.map((c) => <div key={c.name} className="row s"><span className="grow">{c.name}</span><span className="num c">{c.grades.join(' · ')}</span><span className="tag">{agreed(c.grades) ? 'Practised' : 'Split'}</span></div>) : <span className="s soft">{r.status === 'Fixture' ? 'No rubric. This game is a fixture until its evals run.' : 'No rubric: code checked everything here.'}</span>}
            {r.rubric && <span className="c">Rubric scores show as Practised until this task’s grader agrees with people (κ ≥ 0.6).</span>}
          </div>
        </In>
      </div>
      <Aftermath r={r} />
    </>
  )
}

/* 3 ─ Redline: the artefact marked up ─ */
function Redline({ r }: { r: Result }) {
  const { saved } = useArena()
  let body: ReactNode
  if (r.flow === 'interview')
    body = TURNS.filter((t) => t.you).map((t, i) => {
      const c = CRITERIA.find((x) => x.at === i)
      const bad = c && (!agreed(c.grades) || c.grades[0]! < 3)
      return <div key={i} className="ar3-red"><div className="col" style={{ ['--g' as string]: '6px' }}><p className="s soft">Interviewer: {t.them}</p><p className="b" data-bad={bad ? '' : undefined}>You: {t.you}</p></div>{c && <aside className="ar3-margin" data-bad={bad ? '' : undefined}><b>{c.name}</b> {bad ? BETTER[i] ?? c.why : c.why}</aside>}</div>
    })
  else if (r.flow === 'mock' || r.flow === 'quant')
    body = MOCK.map((q, i) => {
      const ok = r.checks.find((c) => c.id === q.id)?.pass ?? true
      return <div key={q.id} className="ar3-red"><div className="col" style={{ ['--g' as string]: '6px' }}><p className="s">{i + 1}. {q.q}</p><p className="b">{ok ? <span>{q.options[q.right]}</span> : <><s className="faint">{q.options[(q.right + 1) % 4]}</s> <span>{q.options[q.right]}</span></>}</p></div>{!ok && <aside className="ar3-margin" data-bad="">{q.why} <span className="c">{saved.includes(q.id) ? 'Saved' : 'Can be saved'}</span></aside>}</div>
    })
  else if (r.flow === 'customer')
    body = <>
      {SCRIPT_LINES.map((l, i) => <div key={i} className="ar3-red"><p className="b" data-bad={l.bad ? '' : undefined}>{l.bad ? <s>{l.t}</s> : l.t}</p>{l.bad && <aside className="ar3-margin" data-bad="">{l.bad}. Ask about what they did, not what they would do.</aside>}</div>)}
      {FACTS.map((f, i) => <div key={f.id} className="ar3-red"><p className="s">{i < 3 ? f.t : 'Hidden fact'}</p><aside className="ar3-margin" data-bad={i >= 3 ? '' : undefined}>{i < 3 ? 'Surfaced' : `Ask: “${ASKS.find((a) => a.id === f.by)!.t}”`}</aside></div>)}
    </>
  else
    body = r.moments.map((m, i) => <div key={i} className="ar3-red"><p className="b" data-bad={!m.ok ? '' : undefined}>{m.label}</p>{(!m.ok || m.detail) && <aside className="ar3-margin" data-bad={!m.ok ? '' : undefined}>{m.detail ?? 'Slower here than the rest of your run.'}</aside>}</div>)
  return (
    <>
      <Head r={r} />
      <In i={1} className="ar3-paper">{body}</In>
      <Aftermath r={r} />
    </>
  )
}

/* 4 ─ Next rep: retry the weakest moment before seeing anything else ─ */
function NextRep({ r }: { r: Result }) {
  const weak = r.moments.find((m) => !m.ok) ?? r.moments[0]!
  const [phase, setPhase] = useState<'retry' | 'shown'>('retry')
  const [pick, setPick] = useState<number | null>(null)
  const options = r.flow === 'interview'
    ? [TURNS[2]!.you, 'A bucket costs one counter per key and allows bursts; a window is exact but stores a log. For team keys I’d take the bucket.', 'Either works, it depends.']
    : r.flow === 'market'
      ? ['Keep the mid at 12', 'Move the mid down to about 10.5', 'Widen to 6 and wait']
      : r.flow === 'customer'
        ? ['Would you use an app for this?', 'How do most people pay you?', 'Our app handles UPI for you.']
        : ['Same as before', 'The worked fix', 'Skip it']
  const good = 1
  return (
    <>
      <In className="col" style={{ ['--g' as string]: '10px', marginBottom: 28 }}>
        <span className="row" style={{ ['--g' as string]: '8px' }}><span className="tag">{r.status}</span><span className="c">{r.title} · {r.when}</span></span>
        <h1 className="d2">{phase === 'retry' ? 'One rep before the report.' : r.headline}</h1>
      </In>
      <In i={1} key={phase} className="card up col" style={{ ['--g' as string]: '14px', padding: 32 }}>
        <span className="c">Your weakest moment · {weak.label}</span>
        <span className="h2">{r.flow === 'interview' ? '“Why a bucket and not a sliding window?”' : r.flow === 'market' ? 'Die 2 shows a 2. Fair value falls to 10.5. Where’s your mid?' : r.flow === 'customer' ? 'Two facts stayed hidden. What do you ask next?' : weak.detail ?? weak.label}</span>
        <div className="col" style={{ ['--g' as string]: '8px' }}>
          {options.map((o, i) => <button key={i} className="ar3-opt" data-on={pick === i ? '' : undefined} data-right={phase === 'shown' && i === good ? '' : undefined} data-wrong={phase === 'shown' && pick === i && i !== good ? '' : undefined} onClick={() => phase === 'retry' && setPick(i)}>{o}</button>)}
        </div>
        {phase === 'retry' ? <button className="btn pri" style={{ alignSelf: 'flex-start' }} disabled={pick == null} onClick={() => setPhase('shown')}>Lock it in</button> : <p className="b">{pick === good ? 'That’s the stronger rep.' : 'The stronger rep is marked.'} It goes into your next round of this room.</p>}
      </In>
      {phase === 'shown' && (
        <In i={2} className="col" style={{ ['--g' as string]: '6px', marginTop: 28 }}>
          <span className="h3">The rest</span>
          {r.checks.map((c) => <div key={c.id} className="ar3-check"><i className="ar3-tick" data-on={c.pass ? '' : undefined} /><span className="grow s">{c.label}</span><span className="c">{c.where}{c.note ? ` · ${c.note}` : ''}</span></div>)}
        </In>
      )}
      {phase === 'shown' && <Aftermath r={r} />}
    </>
  )
}

export const arenaReport: Screen = {
  id: 'arena-report',
  label: 'Arena · Report',
  tab: 'Arena',
  variants: [
    { name: 'Replay', axis: 'scrub the session; each moment opens what happened and a stronger version', render: () => <Tabs>{(r) => <Replay r={r} />}</Tabs> },
    { name: 'Card', axis: 'STU-05 strict: every check pinned to its place on the artefact', render: () => <Tabs>{(r) => <Card r={r} />}</Tabs> },
    { name: 'Redline', axis: 'the artefact itself, marked up like a teacher’s pen', render: () => <Tabs>{(r) => <Redline r={r} />}</Tabs> },
    { name: 'Next rep', axis: 'retry the weakest moment first; the report waits until you have', render: () => <Tabs>{(r) => <NextRep r={r} />}</Tabs> },
  ],
}
