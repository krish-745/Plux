'use client'
/**
 * #studio/system › Lustre: every tactile and motion token, each motion primitive running live, and the shared states
 * with the worst-case data they must survive. Dev only (Studio is behind ?dev). The pickers swap instantly: flipping is
 * a many-times-a-session action, so nothing animates the swap itself.
 * Styles: `.lx-*` in ui.css (Fork C owns it; studio.css is not ours).
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import Count from '@/base/Count'
import Icon from '@/base/Icon'
import { Transition } from '@/base/Transition'
import { FailedSave, ModelDown, NoNotes, NotPossible, Offline, OverCap, StepLoader, type CapLook, type Step } from '@/base/ds/States'

type Data = 'demo' | 'worst' | 'one'

/** Realistic data, and the worst a real student produces: long course names, Hindi, one step, steps with no timing. */
const DATA: Record<Data, { steps: Step[]; reply: string; rule: string; option: string; cost: string }> = {
  demo: {
    steps: [
      { label: 'Reading your answer', secs: 2 },
      { label: 'Checking it against the rubric', secs: 4 },
      { label: 'Grading 3 times', secs: 6 },
      { label: 'Writing your report', secs: 3 }
    ],
    reply: 'Next up is AVL rotations, 12 minutes. Your mid-sem is in 19 days.',
    rule: 'Operating Systems needs Data Structures first.',
    option: 'Data Structures this term',
    cost: 'Operating Systems moves to next term.'
  },
  worst: {
    steps: [
      { label: 'Reading your 14-page lab report on Thermodynamics and Heat Transfer (ME 2102, Section B, re-submission)' },
      { label: 'आपके उत्तर को रूब्रिक से मिला रहे हैं', secs: 14 },
      { label: 'Grading 3 times', secs: 128 },
      { label: 'Writing your report' },
      { label: 'Cross-checking against your Notebook' },
      { label: 'Matching your sketch of the Carnot cycle' },
      { label: 'Linking the evidence to Heat Engines, Entropy, and the Second Law of Thermodynamics' },
      { label: 'Saving' }
    ],
    reply:
      'Next up is “Design and Analysis of Algorithms: Amortised Analysis, Potential Method and Splay Trees”, 45 minutes. आपकी मिड-सेम परीक्षा 19 दिनों में है. The 6.006 lecture on it is due Friday.',
    rule: 'Advanced Computer Architecture and Parallel Processing (CS 4310) needs Computer Organisation (CS 2205) and Operating Systems (CS 3101) first, and the credit cap for this semester is 24.',
    option: 'Computer Organisation and Architecture Laboratory (CS 2206), 2 credits',
    cost: 'CS 4310 moves to the 7th semester, so the elective slot there goes.'
  },
  one: {
    steps: [{ label: 'Saving' }],
    reply: 'Review Recursion, 5 minutes.',
    rule: 'You have 1 credit left.',
    option: 'A 1-credit seminar',
    cost: '1 hour a week.'
  }
}

const LOOKS: { id: CapLook; label: string; axis: string }[] = [
  { id: 'reply', label: 'Reply', axis: 'In the conversation, Plain mode’s voice (picked)' },
  { id: 'strip', label: 'Strip', axis: 'Ambient: a quiet line with an empty gauge' },
  { id: 'rest', label: 'Rest', axis: 'Character: Plux resting, one key' }
]

const PRESS = [
  ['--press-btn', '0.97', 'Buttons, pills, tabs', 'pill'],
  ['--press-card', '0.99', 'Cards and rows', 'card'],
  ['--press-icon', '0.94', 'Round icon buttons', 'icon']
] as const
const TIMES = [
  ['--m-hover', '150 ms', 'Hover: colour and light only'],
  ['--m-press', '140 ms', 'Press in'],
  ['--m-release', '220 ms', 'Release, settles back'],
  ['--m-pop', '220 ms', 'Small arrivals: a tick, a tooltip'],
  ['--m-enter', '300 ms', 'Arriving: a page, a state, a dealt card'],
  ['--m-exit', '150 ms', 'Leaving: always faster than arriving'],
  ['--m-step', '40 ms', 'Stagger step (30–80, a group under 300)'],
  ['--m-out', '.23, 1, .32, 1', 'The ease-out on /mvp, for entering and leaving; --m-in is the same curve there'],
  ['--tile', '44 px', 'Header tiles: places, streak, points (--tile-r 12 px)']
] as const
const PLACES = ['Today', 'Plan', 'Board', 'Arena', 'Notebook', 'You']

/** A dev picker: a segmented control whose choice also lives in the URL, so a reload keeps it. */
function Pick<T extends string>({ label, items, value, onChange }: { label: string; items: { id: T; label: string }[]; value: T; onChange: (v: T) => void }) {
  return (
    <SegmentedControl className="ui-seg" aria-label={label} value={value} onValueChange={(v) => v && onChange(v as T)}>
      <SegmentedControlIndicator className="ui-seg-ind" />
      {items.map((m) => (
        <SegmentedControlItem key={m.id} value={m.id} className="ui-seg-item">
          {m.label}
        </SegmentedControlItem>
      ))}
    </SegmentedControl>
  )
}

function useParam<T extends string>(key: string, fallback: T, allowed: readonly T[]) {
  const [v, setV] = useState<T>(() => {
    const got = new URLSearchParams(window.location.search).get(key) as T | null
    return got && allowed.includes(got) ? got : fallback
  })
  useEffect(() => {
    const q = new URLSearchParams(window.location.search)
    const want = v === fallback ? null : v
    if (q.get(key) === want) return
    /* Edit only this key, so a bare `?dev` stays bare. */
    const rest = window.location.search.slice(1).split('&').filter((p) => p && !p.startsWith(`${key}=`))
    if (want) rest.push(`${key}=${want}`)
    window.history.replaceState(null, '', `${window.location.pathname}${rest.length ? `?${rest.join('&')}` : ''}${window.location.hash}`)
  }, [key, v, fallback])
  return [v, setV] as const
}

export default function LustreLab() {
  const [data, setData] = useParam<Data>('data', 'demo', ['demo', 'worst', 'one'])
  const [cap, setCap] = useParam<CapLook>('cap', 'reply', ['reply', 'strip', 'rest'])
  const [at, setAt] = useState(1)
  const [page, setPage] = useState(0)
  const [deal, setDeal] = useState(0)
  const [ready, setReady] = useState(true)
  const [place, setPlace] = useState({ at: 0, dir: 'down' })
  const [n, setN] = useState(340)
  const d = DATA[data]
  const last = d.steps.length

  return (
    <section className="ds-sec lx">
      <h2>Lustre</h2>
      <p className="ds-note">The tactile and motion tokens every /mvp part reads (tokens.css, transitions.css), the shared motion primitives, and the shared states. Press, Tab and hover everything here.</p>

      <h3 className="lx-sub">Press</h3>
      <div className="lx-row">
        {PRESS.map(([t, v, what, kind]) => (
          <figure key={t} className="lx-tok">
            {kind === 'pill' && <button className="pill">Start · 10 min</button>}
            {kind === 'card' && (
              <button className="row-card lx-card">
                <span className="row-copy">
                  <b>Tonight’s cards</b>
                  <small>Six, all from yesterday</small>
                </span>
                <Icon name="chev" size={18} />
              </button>
            )}
            {kind === 'icon' && (
              <button className="tool" aria-label="Close">
                <Icon name="close" size={20} />
              </button>
            )}
            <figcaption>
              <code>{t}</code> {v} · {what}
            </figcaption>
          </figure>
        ))}
      </div>

      <h3 className="lx-sub">Time and curve</h3>
      <dl className="lx-times">
        {TIMES.map(([t, v, what]) => (
          <div key={t}>
            <dt>
              <code>{t}</code>
            </dt>
            <dd>
              <b>{v}</b> {what}
            </dd>
          </div>
        ))}
      </dl>

      <h3 className="lx-sub">Ring, target, shadow, ink</h3>
      <div className="lx-row">
        <figure className="lx-tok">
          <a href="#studio/system" className="pill small">
            Tab to me
          </a>
          <figcaption>
            <code>--ring-w</code> 2 px, <code>--ring-gap</code> 3 px, amber. One ring on everything focusable.
          </figcaption>
        </figure>
        <figure className="lx-tok">
          <span className="lx-target">
            <button className="mv-else-btn">Something else</button>
          </span>
          <figcaption>
            <code>--target</code> 44 px. The dashed band is the hit area; the drawing stays 32 px.
          </figcaption>
        </figure>
        <figure className="lx-tok">
          <span className="lx-crisp lu-crisp">Raised</span>
          <figcaption>
            <code>--shadow-crisp</code> + <code>--edge-hair</code>: a step lighter, a hairline edge.
          </figcaption>
        </figure>
        <figure className="lx-tok">
          <span className="lx-inks">
            {['--paper-ink', '--paper-ink-2', '--paper-ink-3', '--paper-warn', '--danger'].map((t) => (
              <i key={t} style={{ '--c': `var(${t})` } as CSSProperties} title={t} />
            ))}
          </span>
          <figcaption>
            Inks on paper: <code>--paper-ink</code>, <code>-2</code>, <code>-3</code>, <code>--paper-warn</code>; <code>--danger</code>; the header's <code>--tile-hover</code> and <code>--tile-on</code> (over <code>--header-fade</code>).
          </figcaption>
        </figure>
      </div>

      <h3 className="lx-sub">Motion primitives</h3>
      <div className="lx-grid">
        <figure className="lx-demo">
          <div className="lx-stage">
            <Transition name="page" mode="out-in">
              <div key={page} className="lx-place">
                <b>{PLACES[page % PLACES.length]}</b>
                <small>A place</small>
              </div>
            </Transition>
          </div>
          <button className="pill small" onClick={() => setPage((p) => p + 1)}>
            Go to the next place
          </button>
          <figcaption>
            Page change: <code>.page-enter-*</code> on /mvp. In 300 ms, a 6 px rise out of a 2 px blur; out 150 ms, a fade. <code>html[data-nav=key]</code> cuts it.
          </figcaption>
        </figure>

        <figure className="lx-demo">
          <div className="lx-stage">
            <div key={deal} className="lx-hand lu-deal">
              {['Recursion', 'Trees', 'Graphs', 'Heaps', 'Sorting', 'Hashing'].map((c) => (
                <span key={c} className="lx-mini">
                  {c}
                </span>
              ))}
            </div>
          </div>
          <button className="pill small" onClick={() => setDeal((x) => x + 1)}>
            Deal again
          </button>
          <figcaption>
            Cards entering a hand: <code>.lu-deal</code>. 40 ms apart from 96%, never from nothing.
          </figcaption>
        </figure>

        <figure className="lx-demo">
          <div className="lx-stage">
            <div className="lu-reveal lx-reveal" data-state={ready ? 'ready' : 'loading'} aria-busy={!ready}>
              <div className="lu-skel lx-skel" aria-hidden="true">
                <span className="ui-skeleton" style={{ width: '60%' }} />
                <span className="ui-skeleton" style={{ width: '85%' }} />
                <span className="ui-skeleton" style={{ width: '40%' }} />
              </div>
              <div className="lx-content">
                <b>Keep your Recursion card</b>
                <small>Proven in August, 2 of 4 since.</small>
              </div>
            </div>
          </div>
          <button className="pill small" onClick={() => setReady((r) => !r)}>
            {ready ? 'Load again' : 'Show it'}
          </button>
          <figcaption>
            Skeleton to content: <code>.lu-reveal[data-state]</code>. One cell, so nothing reflows; reverses mid-way.
          </figcaption>
        </figure>

        <figure className="lx-demo">
          <div className="lx-stage lx-stage-rail">
            <ul className="lu-rail lx-rail" style={{ '--at': place.at, '--n': PLACES.length } as CSSProperties} data-dir={place.dir}>
              {PLACES.map((p, i) => (
                <li key={p}>
                  <button className={i === place.at ? 'on' : undefined} aria-current={i === place.at ? 'page' : undefined} onClick={() => setPlace((s) => ({ at: i, dir: i < s.at ? 'up' : 'down' }))}>
                    {p}
                  </button>
                </li>
              ))}
            </ul>
          </div>
          <figcaption>
            A rail indicator: <code>.lu-rail</code> with <code>--at</code>, <code>--n</code>, <code>data-dir</code>. The leading edge goes first, the other follows 30 ms later.
          </figcaption>
        </figure>

        <figure className="lx-demo">
          <div className="lx-stage lx-num">
            <span className="lx-big">
              <Count value={n} />
            </span>
            <span className="lx-big">
              <span key={n} className="lu-num">
                {n % 7}
              </span>
              <small> proofs this week</small>
            </span>
          </div>
          <button className="pill small" onClick={() => setN((x) => x + 13)}>
            Add 13
          </button>
          <figcaption>
            Number changes: <code>&lt;Count&gt;</code> rolls every digit, the last two a beat later; <code>.lu-num</code> for a plain number. 300 ms, no overshoot.
          </figcaption>
        </figure>
      </div>

      <h3 className="lx-sub">States</h3>
      <div className="lx-pickers">
        <Pick label="Data" items={[{ id: 'demo', label: 'Demo data' }, { id: 'worst', label: 'Worst case' }, { id: 'one', label: 'One' }]} value={data} onChange={setData} />
        <span className="lx-gap" />
        <button className="pill small" onClick={() => setAt((a) => (a >= last ? 0 : a + 1))}>
          {at >= last ? 'Start again' : 'Next step'}
        </button>
      </div>
      <div className="lx-states">
        <div className="lx-col">
          <small className="lx-cap">Loading names its step (G5)</small>
          <StepLoader steps={d.steps} at={Math.min(at, last - 1)} state={at >= last ? 'done' : 'working'} />
          <StepLoader steps={d.steps} at={Math.min(at, last - 1)} state="slow" open={false} />
        </div>
        <div className="lx-col">
          <small className="lx-cap">Offline, failed save</small>
          <Offline />
          <FailedSave />
          <small className="lx-cap">Model down (R-012, R-374)</small>
          <ModelDown reply={d.reply} />
        </div>
        <div className="lx-col">
          <small className="lx-cap">Over the daily cap (R-271)</small>
          <Pick label="Over the cap: version" items={LOOKS} value={cap} onChange={setCap} />
          <small className="lx-axis">{LOOKS.find((l) => l.id === cap)?.axis}</small>
          <OverCap key={cap} look={cap} />
          <small className="lx-cap">No notes (R-260)</small>
          <NoNotes onRephrase={() => {}} />
          <small className="lx-cap">Not possible (R-011)</small>
          <NotPossible rule={d.rule} option={d.option} cost={d.cost} />
        </div>
      </div>
    </section>
  )
}
