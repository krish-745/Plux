/* Round 3: Today. Five structures over one engine (today-kit), so every variant carries every feature:
 *   Deck on desk  the liked Deck and Desk fused: the pile is the step, the deck and the changes; the desk holds the rest
 *   Fold          the first screen is only the step; scroll folds it into a bar and the whole desk rises in
 *   Tonight       time-first: tonight's minutes are a ruler you fill; the stop line is where Plux stops asking
 *   Week          week-first: seven days, today wide; to-dos you accept land on their day; packs charge across days
 *   Lamp          the quietest: one sentence lit, everything else behind labelled edges and the bubble
 * Plux sits top-left in every one and asks its questions in its bubble, never across the page. */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { In, Pin, type Screen } from '../kit'
import {
  AddOwn, CHANGES, ChangeBody, ChangeLog, Comeback, ComebackSkip, Continuity, DAYS, DeckPlay, EXAMS, Else, ExamChips, ExamList, Journeys,
  PACKS, PackObj, PlanStrip, Reckoning, StopDay, StopLine, TODAY_IDX, TODOS, TimePick, TodayShell, TodoBody, WEEK, WeekDots, WhyThis,
  act, dayDone, deckLeft, deckOf, effMinutes, g, kindWord, onPlan, openTodos, pendingChanges, proofDays, stepOf, useToday,
} from './today-kit'
import './today.css'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

/** The step, or what replaces it: the comeback warm-up, the stop, or the exam-week slot. */
function StepFace({ big }: { big?: boolean }) {
  const s = useToday()
  const step = stepOf(s)
  if (dayDone(s)) return <StopDay />
  if (s.scenario === 'comeback' && s.cb.stage !== 'done') return <div className="col" style={g(12)}><Comeback /><ComebackSkip /></div>
  return (
    <div className="col" style={g(14)}>
      <Continuity />
      <div key={step.id} className="col td3-swap" style={g(8)}>
        <h1 className={big ? 'd1' : 'd2'}>{step.title}</h1>
        <p className="b soft">{step.why}</p>
        <WhyThis step={step} />
      </div>
      {s.scenario === 'comeback' && <Comeback />}
      {s.scenario === 'slammed' && <p className="s soft">Slammed: today is a 5-minute dose. What slips: Graphs starts next week, and Saturday’s practice waits.</p>}
      {s.scenario === 'exam' && <p className="s soft">Exam week. New cards wait; the deck is 2 cards of revision.</p>}
      <TimePick />
      <div className="row" style={g(8)}><button className="btn pri lg" onClick={() => act.start(step)}>Start · {step.min} min</button></div>
      <Else />
    </div>
  )
}

/* ── 1. Deck on desk ─────────────────────────────────── */
/** To-dos as a pad of notes: one on top, the rest are their tabs. Click a tab to bring it up. */
function TodoStack() {
  const s = useToday()
  const list = openTodos(s)
  const [top, setTop] = useState<string | null>(null)
  const t = list.find((x) => x.id === top) ?? list[0]
  if (!t) return <p className="s soft">Nothing waiting. Everything is on your plan.</p>
  return (
    <div className="col" style={g(6)}>
      <div className="td3-note"><TodoBody key={t.id} t={t} /></div>
      {list.filter((x) => x.id !== t.id).map((x) => <button key={x.id} className="td3-notetab" onClick={() => setTop(x.id)}><span className="tag">{x.kind}</span><span className="s grow">{x.t}</span></button>)}
    </div>
  )
}

type PileItem = { id: string; label: string; body: (next: () => void) => ReactNode }
function DeckDesk() {
  const s = useToday()
  const { core, optional } = deckOf(s)
  const [idx, setIdx] = useState(0)
  const items: PileItem[] = [
    { id: 'step', label: 'Your step', body: () => <StepFace /> },
    ...[...core, ...optional].map((c) => ({ id: c.id, label: kindWord(c), body: (nx: () => void) => (
      <div className="col" style={g(12)}>
        <span className="c">{kindWord(c)}{c.optional ? ' · optional' : ''}</span>
        <h2 className="h1">{c.title}</h2>
        <p className="s soft">{c.line}</p>
        <DeckPlay card={c} onNext={nx} />
      </div>
    ) })),
    ...CHANGES.map((c) => ({ id: c.id, label: c.tier === 'proposed' ? 'Plux asks' : 'Changed', body: (nx: () => void) => <div className="col" style={g(12)}><ChangeBody id={c.id} /><button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={nx}>Next</button></div> })),
    { id: 'end', label: 'Done', body: () => <div className="col" style={g(12)}><h2 className="h1">That’s the pile.</h2><p className="s soft">What changed tonight:</p><ChangeLog n={5} /></div> },
  ]
  const next = () => setIdx((i) => Math.min(i + 1, items.length - 1))
  const pos = (i: number) => (i < idx ? 'gone' : i - idx > 3 ? 'far' : String(i - idx))
  const isDone = (id: string) => !!s.deck[id] || ['approved', 'declined', 'undone'].includes(s.changes[id] ?? '')
  return (
    <TodayShell right={<ExamChips />}>
      <div className="page td3-dd">
        <In i={1} className="col td3-desk-l" style={g(28)}>
          <div className="td3-ticket col" style={g(4)}>
            <span className="c">Next exam</span>
            <b className="num d2">{EXAMS[0]!.inDays} days</b>
            <span className="s">{EXAMS[0]!.course} · {EXAMS[0]!.what}</span>
            <span className="c">then {EXAMS[1]!.course} {EXAMS[1]!.what}, {EXAMS[1]!.when}</span>
          </div>
          <div className="col" style={g(10)}><WeekDots /><StopLine /></div>
          <div className="td3-packrow">
            {PACKS.map((p, i) => <div key={p.tier} className="td3-packfan" style={{ ['--k' as string]: i } as CSSProperties}><PackObj p={p} /></div>)}
          </div>
        </In>
        <In i={0} className="col" style={g(16)}>
          <div className="td3-pile">
            {items.map((it, i) => <div key={it.id} className="td3-pcard" data-pos={pos(i)} aria-hidden={i !== idx}>{it.body(next)}</div>)}
          </div>
          <div className="row td3-pips" style={g(4)} aria-label="The pile">
            {items.map((it, i) => <button key={it.id} data-on={i === idx ? '' : undefined} data-done={isDone(it.id) ? '' : undefined} onClick={() => setIdx(i)} title={it.label} aria-label={it.label} />)}
            <span className="c grow" style={{ textAlign: 'right' }}>{items[idx]!.label} · {idx + 1} of {items.length}</span>
          </div>
        </In>
        <In i={2} className="col td3-desk-r" style={g(14)}>
          <div className="row between"><span className="h3">To-dos</span><span className="c">{openTodos(s).length} waiting</span></div>
          <TodoStack />
          <AddOwn />
          <PlanStrip />
        </In>
      </div>
      <section className="page td3-below">
        <In i={3} className="td3-belowgrid">
          <Reckoning />
          <Journeys />
          <div className="col" style={g(8)}><span className="h3">What changed</span><ChangeLog n={4} /></div>
        </In>
      </section>
      <Pin n={1} float style={{ left: 40, top: 84 }}>Plux asks here, in its bubble: what tonight is like, one loaded question, a missing exam date.</Pin>
      <Pin n={2} float style={{ right: 40, top: 120 }}>The pile is the step, then the deck, then Plux’s changes. The desk holds what you glance at: exams, the week, packs, to-dos.</Pin>
    </TodayShell>
  )
}

/* ── 2. Fold ─────────────────────────────────────────── */
function Fold() {
  const s = useToday()
  const [folded, setFolded] = useState(false)
  const [play, setPlay] = useState<string | null>(null)
  const sentinel = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = sentinel.current
    if (!el) return
    const io = new IntersectionObserver(([e]) => setFolded(!e!.isIntersecting), { rootMargin: '-72px 0px 0px 0px' })
    io.observe(el)
    return () => io.disconnect()
  }, [])
  const step = stepOf(s)
  const left = deckLeft(s)
  const { core, optional } = deckOf(s)
  const all = [...core, ...optional]
  const card = all.find((c) => c.id === play) ?? left[0]
  return (
    <TodayShell right={<ExamChips />}>
      <div className={cx('td3-foldbar', folded && 'on')} aria-hidden={!folded}>
        <span className="h3 grow">{dayDone(s) ? 'That’s today' : step.title}</span>
        <span className="c num">{s.spent} of {effMinutes(s)} min</span>
        {!dayDone(s) && <button className="btn pri sm" onClick={() => act.start(step)}>Start · {step.min} min</button>}
      </div>
      <section className="td3-hero">
        <In i={0} className="td3-hero-in"><StepFace big /></In>
        <In i={2} className="row td3-peek" style={g(28)}>
          <button className="s" onClick={() => document.getElementById('td3-desk')?.scrollIntoView({ behavior: 'smooth' })}>Deck · {left.length} left</button>
          <span className="s">To-dos · {openTodos(s).length}</span>
          <span className="s">Changes · {pendingChanges(s).length} for a yes</span>
          <span className="s">Packs · {PACKS.filter((p) => p.have >= p.need && s.packs[p.tier] !== 'open').length} ready</span>
          <span className="s">Week · {proofDays(s)} of {WEEK.target}</span>
        </In>
        <div ref={sentinel} className="td3-sentinel" />
      </section>
      <section id="td3-desk" className="page td3-fdesk">
        <div className="td3-fgrid">
          <div className="td3-obj span2">
            <div className="row between"><span className="h3">Daily deck</span><span className="c num">{left.length} of {all.length} left</span></div>
            <div className="row" style={{ ...g(24), alignItems: 'flex-start', marginTop: 16 }}>
              <div className="td3-fan" style={{ ["--n" as string]: all.length } as CSSProperties}>
                {all.map((c, i) => <button key={c.id} className="td3-fcard" data-done={s.deck[c.id] ? '' : undefined} data-on={card?.id === c.id ? '' : undefined} style={{ ['--k' as string]: i } as CSSProperties} onClick={() => setPlay(c.id)}><span className="c">{kindWord(c)}</span><b className="s">{c.title}</b></button>)}
              </div>
              {card ? <div className="col grow" style={g(10)}><span className="c">{kindWord(card)}</span><span className="h2">{card.title}</span><p className="s soft">{card.line}</p><DeckPlay key={card.id} card={card} onNext={() => setPlay(null)} /></div> : <p className="s soft grow">Deck done. It deals again tomorrow.</p>}
            </div>
          </div>
          <div className="td3-obj col" style={g(14)}><span className="h3">The week</span><WeekDots /><StopLine /></div>
          <div className="td3-obj col" style={g(12)}>
            <div className="row between"><span className="h3">To-dos</span><span className="c">{openTodos(s).length} waiting</span></div>
            <TodoStack />
            <AddOwn />
          </div>
          <div className="td3-obj col" style={g(10)}><span className="h3">On your plan</span><PlanStrip /></div>
          <div className="td3-obj col" style={g(10)}>
            <span className="h3">What Plux changed</span>
            <div className="td3-cstack">{CHANGES.map((c, i) => <div key={c.id} className="td3-ccard" style={{ ['--k' as string]: i } as CSSProperties}><ChangeBody id={c.id} /></div>)}</div>
          </div>
          <div className="td3-obj col" style={g(10)}><span className="h3">Packs</span>{PACKS.map((p) => <PackObj key={p.tier} p={p} flat />)}</div>
          <div className="td3-obj col" style={g(10)}><span className="h3">Exams</span><ExamList /></div>
          <div className="td3-obj"><Reckoning /></div>
          <div className="td3-obj"><Journeys /></div>
          <div className="td3-obj span2 col" style={g(10)}><span className="h3">What changed tonight</span><ChangeLog /></div>
        </div>
      </section>
      <Pin n={1} float style={{ right: 40, top: 96 }}>First screen: the step, nothing else. The peek row names what waits. Scroll and the step folds into a bar; the desk rises.</Pin>
    </TodayShell>
  )
}

/* ── 3. Tonight ──────────────────────────────────────── */
function Tonight() {
  const s = useToday()
  const step = stepOf(s)
  const m = effMinutes(s)
  const { core, optional } = deckOf(s)
  const deckMin = Math.round(core.length * 1.5)
  const [open, setOpen] = useState<'step' | 'deck' | 'todo'>('step')
  const [di, setDi] = useState(0)
  const cards = [...core, ...optional]
  /* The step goes first; the deck fills what's left before the stop line; cards that don't fit wait, past the line. */
  const own = onPlan(s).filter((p) => p.day === 'Today' || p.day === DAYS[TODAY_IDX])
  const fit = Math.max(0, Math.min(core.length, Math.floor((m - step.min) / 1.5)))
  const blocks: { id: 'deck' | 'step' | 'todo'; t: string; min: number; over?: boolean }[] = [
    { id: 'step', t: step.title, min: step.min },
    ...(fit ? [{ id: 'deck' as const, t: `Deck, ${fit} of ${core.length} cards`, min: Math.round(fit * 1.5) }] : []),
    ...own.map((p) => ({ id: 'todo' as const, t: p.t, min: 10, over: true })),
    ...(fit < core.length ? [{ id: 'deck' as const, t: `${core.length - fit} cards wait for tomorrow`, min: Math.round((core.length - fit) * 1.5), over: true }] : []),
  ]
  void deckMin
  const inside = blocks.filter((b) => !b.over).reduce((a, b) => a + b.min, 0)
  const used = blocks.reduce((a, b) => a + b.min, 0)
  const total = Math.max(m, used)
  const cur = cards[di]
  return (
    <TodayShell right={<ExamChips />}>
      <div className="page td3-tn">
        <In i={0} className="row between" style={{ alignItems: 'flex-end' }}>
          <div className="col" style={g(6)}>
            <span className="c">Tonight, from {s.scenario === 'slammed' ? 'whenever you can' : '8:30 pm'}</span>
            <h1 className="d1 num">{m} minutes</h1>
            <Continuity />
          </div>
          <div className="col" style={{ ...g(8), alignItems: 'flex-end' }}>
            <TimePick />
            {s.scenario !== 'slammed' && <input className="td3-range" type="range" min={5} max={60} step={5} value={s.minutes} onChange={(e) => act.minutes(Number(e.target.value))} aria-label="Minutes tonight" />}
          </div>
        </In>
        <In i={1} className="td3-ruler">
          {blocks.map((b, i) => <button key={`${b.id}-${i}`} className="td3-blk" data-over={b.over ? '' : undefined} data-on={open === b.id && !b.over ? '' : undefined} style={{ flex: b.min }} onClick={() => setOpen(b.id)}><span className="s">{b.t}</span><span className="c num">{b.min} min</span></button>)}
          {m > inside && <span className="td3-free" style={{ flex: m - inside, order: blocks.findIndex((b) => b.over) === -1 ? 99 : 0 }}><span className="c">{m - inside} min free</span></span>}
          <i className="td3-stopmark" style={{ left: `${(m / total) * 100}%` }}><span className="c">Stop line</span></i>
          <i className="td3-spent" style={{ width: `${Math.min(100, (s.spent / total) * 100)}%` }} />
        </In>
        {used > m && <p className="c" style={{ marginTop: 8 }}>Past the stop line: Plux won’t ask for these tonight. Keep going only if you want to.</p>}
        <In i={2} className="td3-tnwork">
          <div className="td3-obj">
            {dayDone(s) ? <StopDay /> : s.scenario === 'comeback' && s.cb.stage !== 'done' ? <div className="col" style={g(10)}><Comeback /><ComebackSkip /></div>
              : open === 'deck' && cur ? (
                <div className="col" style={g(10)}>
                  <div className="row between"><span className="c">{kindWord(cur)} · card {di + 1} of {cards.length}</span><span className="row" style={g(4)}>{cards.map((c, i) => <button key={c.id} className="td3-mini" data-on={i === di ? '' : undefined} data-done={s.deck[c.id] ? '' : undefined} onClick={() => setDi(i)} aria-label={c.title} />)}</span></div>
                  <h2 className="h1">{cur.title}</h2><p className="s soft">{cur.line}</p>
                  <DeckPlay key={cur.id} card={cur} onNext={() => setDi((i) => Math.min(i + 1, cards.length - 1))} />
                </div>
              ) : open === 'todo' ? <div className="col" style={g(10)}><span className="h2">Tonight’s own to-dos</span><PlanStrip /></div>
              : (
                <div className="col" style={g(10)}>
                  <h2 className="d2">{step.title}</h2><p className="b soft">{step.why}</p><WhyThis step={step} />
                  {s.scenario === 'comeback' && <Comeback />}
                  <div className="row" style={g(8)}><button className="btn pri lg" onClick={() => act.start(step)}>Start · {step.min} min</button><button className="btn txt" onClick={() => setOpen('deck')}>Deal the deck first</button></div>
                  <Else />
                </div>
              )}
          </div>
          <div className="col" style={g(16)}>
            <div className="td3-obj col" style={g(10)}>
              <span className="h3">Past the stop line: this week</span>
              <div className="td3-lane">
                {['Fri', 'Sat', 'Sun', 'Mon'].map((d) => (
                  <div key={d} className="col td3-laneday" style={g(6)}>
                    <span className="c">{d}</span>
                    {d === 'Fri' && <span className="tag">CS 201 quiz</span>}
                    {d === 'Mon' && <span className="tag">CS 210 mid-sem</span>}
                    {onPlan(s).filter((p) => p.day === d).map((p) => <span key={p.id} className="tag" title={p.t}>{p.t.split(' ').slice(0, 3).join(' ')}…</span>)}
                    {d === 'Sun' && <span className="c">Silver pack due</span>}
                  </div>
                ))}
              </div>
              <span className="c">Accepted to-dos land on their day here.</span>
            </div>
            <div className="td3-obj col" style={g(12)}><span className="h3">Waiting for a yes</span>{openTodos(s).slice(0, 2).map((t) => <TodoBody key={t.id} t={t} dense />)}<AddOwn /></div>
          </div>
          <div className="col" style={g(16)}>
            <div className="td3-obj col" style={g(14)}><span className="h3">Since yesterday</span>{CHANGES.map((c) => <ChangeBody key={c.id} id={c.id} />)}</div>
            <div className="td3-obj col" style={g(10)}><span className="h3">Packs</span>{PACKS.map((p) => <PackObj key={p.tier} p={p} flat />)}</div>
          </div>
        </In>
        <In i={3} className="td3-belowgrid">
          <div className="col" style={g(14)}><WeekDots /><ExamList /></div>
          <Reckoning />
          <Journeys />
        </In>
        <In i={4} className="col" style={g(8)}><span className="h3">What changed</span><ChangeLog /></In>
      </div>
      <Pin n={1} float style={{ right: 40, top: 96 }}>Time is the object. Drag the minutes; the blocks re-fit; the stop line is where Plux stops asking. Things past it wait on their day.</Pin>
    </TodayShell>
  )
}

/* ── 4. Week ─────────────────────────────────────────── */
const DATES = [30, 1, 2, 3, 4, 5, 6]
function Week() {
  const s = useToday()
  const step = stepOf(s)
  const left = deckLeft(s)
  const [last, setLast] = useState(false)
  const [tray, setTray] = useState(true)
  const suggest = openTodos(s)
  return (
    <TodayShell right={<ExamChips />}>
      <div className="page td3-wk" data-tray={tray ? '' : undefined}>
        <In i={0} className="row between">
          <div className="col" style={g(4)}><h1 className="h1 num">This week, {s.proofs} proofs · {proofDays(s)} of {WEEK.target} proof-days</h1><Continuity /></div>
          <div className="row" style={g(8)}><button className="btn txt" onClick={() => setLast((x) => !x)}>{last ? 'Hide last week' : 'Show last week'}</button>{!tray && <button className="btn sec sm" onClick={() => setTray(true)}>Plux suggests · {suggest.length}</button>}</div>
        </In>
        {s.scenario === 'comeback' && <In i={1} className="td3-gap"><span className="s">Away 9 days, from Tue 24 Nov. Your own line is 6, so this is a comeback.</span></In>}
        {last && <In i={1} className="td3-lastweek"><Reckoning open /></In>}
        <In i={2} className="td3-wkrow">
          {DAYS.map((d, i) => (
            <div key={d} className="td3-wkcol" data-today={i === TODAY_IDX ? '' : undefined} data-past={i < TODAY_IDX ? '' : undefined}>
              <div className="row between"><span className="s">{d} {DATES[i]}</span><span className="td3-day sm" data-on={s.days.includes(i) ? '' : undefined} /></div>
              {i === 0 && <div className="td3-ev"><ChangeBody id="c-graphs" dense /></div>}
              {i === 2 && <div className="td3-ev"><ChangeBody id="c-cs201" dense /></div>}
              {i === TODAY_IDX && (
                <div className="col" style={g(14)}>
                  {dayDone(s) ? <StopDay /> : s.scenario === 'comeback' && s.cb.stage !== 'done' ? <><Comeback /><ComebackSkip /></> : (
                    <>
                      <h2 className="h1">{step.title}</h2>
                      <p className="s soft">{step.why}</p>
                      <WhyThis step={step} />
                      {s.scenario === 'comeback' && <Comeback />}
                      <TimePick />
                      <button className="btn pri" style={{ alignSelf: 'flex-start' }} onClick={() => act.start(step)}>Start · {step.min} min</button>
                      <Else />
                    </>
                  )}
                  <StopLine />
                  <div className="td3-ev col" style={g(6)}>
                    <span className="c">Deck · {left.length} left{left[0] ? ` · ${kindWord(left[0])}` : ''}</span>
                    {left[0] ? <><b className="s">{left[0].title}</b><DeckPlay key={left[0].id} card={left[0]} /></> : <span className="s">Done for today.</span>}
                  </div>
                  <div className="td3-ev ghosty"><ChangeBody id="c-timed" /></div>
                  {onPlan(s).filter((p) => p.day === 'Today').map((p) => <span key={p.id} className="tag">{p.t}</span>)}
                  <AddOwn />
                </div>
              )}
              {i === 4 && <span className="tag">CS 201 quiz</span>}
              {TODOS.filter((t) => t.day === d && i !== TODAY_IDX && ['accepted', 'checking', 'notyet', 'checked'].includes(s.todos[t.id]?.st ?? '')).map((t) => <div key={t.id} className="td3-ev td3-landed"><TodoBody t={t} dense /></div>)}
            </div>
          ))}
        </In>
        <In i={3} className="td3-packspan">
          {PACKS.map((p) => <div key={p.tier} className="td3-span" data-tier={p.tier}><PackObj p={p} flat /></div>)}
        </In>
        <In i={4} className="td3-belowgrid"><ExamList /><Journeys /><div className="col" style={g(8)}><span className="h3">What changed</span><ChangeLog n={4} /></div></In>
        {tray && (
          <aside className="td3-tray">
            <div className="row between"><span className="h3">Plux suggests</span><button className="btn txt" onClick={() => setTray(false)}>Hide</button></div>
            <span className="c">Add one and it lands on its day.</span>
            <TodoStack />
            <AddOwn />
          </aside>
        )}
      </div>
      <Pin n={1} float style={{ right: 40, top: 96 }}>The week is the page; today is the wide column. A to-do you add lands on its day; changes sit on the day they happened; packs charge underneath.</Pin>
    </TodayShell>
  )
}

/* ── 5. Lamp ─────────────────────────────────────────── */
type Edge = 'deck' | 'todos' | 'changes' | 'week' | 'packs' | null
function Lamp() {
  const s = useToday()
  const [edge, setEdge] = useState<Edge>(null)
  const left = deckLeft(s)
  const card = left[0]
  const readyPacks = PACKS.filter((p) => p.have >= p.need && s.packs[p.tier] !== 'open').length
  const tabs: { id: Exclude<Edge, null>; t: string; side: 'l' | 'r' }[] = [
    { id: 'deck', t: `Deck · ${left.length}`, side: 'l' },
    { id: 'changes', t: `Changes · ${pendingChanges(s).length} for a yes`, side: 'l' },
    { id: 'todos', t: `To-dos · ${openTodos(s).length}`, side: 'r' },
    { id: 'packs', t: `Packs · ${readyPacks} ready`, side: 'r' },
    { id: 'week', t: `Week · ${proofDays(s)} of ${WEEK.target}`, side: 'r' },
  ]
  const cur = tabs.find((t) => t.id === edge)
  return (
    <TodayShell right={<ExamChips />}>
      <div className={cx('td3-lamp', edge && 'dim')}>
        <In i={0} className="td3-lamp-in"><StepFace big /></In>
        <In i={1} className="td3-lamp-foot"><StopLine /></In>
      </div>
      {(['l', 'r'] as const).map((side) => (
        <nav key={side} className={cx('td3-edges', side)}>
          {tabs.filter((t) => t.side === side).map((t) => <button key={t.id} data-on={edge === t.id ? '' : undefined} onClick={() => setEdge(edge === t.id ? null : t.id)}>{t.t}</button>)}
        </nav>
      ))}
      <div className={cx('td3-drawer', cur && 'on', cur?.side ?? 'r')} aria-hidden={!cur}>
        {cur && (
          <div className="col" style={g(16)}>
            <div className="row between"><span className="h2">{cur.t.split(' · ')[0]}</span><button className="btn txt" onClick={() => setEdge(null)}>Close</button></div>
            {edge === 'deck' && (card ? <div className="col" style={g(10)}><span className="c">{kindWord(card)} · {left.length} left</span><span className="h2">{card.title}</span><p className="s soft">{card.line}</p><DeckPlay key={card.id} card={card} /></div> : <p className="s soft">Deck done for today.</p>)}
            {edge === 'changes' && CHANGES.map((c) => <ChangeBody key={c.id} id={c.id} />)}
            {edge === 'todos' && <>{TODOS.map((t) => <div key={t.id} className="td3-ev"><TodoBody t={t} dense /></div>)}<AddOwn /><PlanStrip /></>}
            {edge === 'packs' && PACKS.map((p) => <PackObj key={p.tier} p={p} flat />)}
            {edge === 'week' && <><WeekDots /><ExamList /><Reckoning open /><Journeys /><span className="h3">What changed</span><ChangeLog /></>}
          </div>
        )}
      </div>
      <Pin n={1} float style={{ left: 40, top: 96 }}>One thing is lit: the step. Every other part of Today is a labelled edge, one click away, and Plux’s questions wait in its bubble.</Pin>
    </TodayShell>
  )
}

export const today: Screen = {
  id: 'today',
  label: 'Today',
  tab: 'Today',
  variants: [
    { name: 'Deck on desk', axis: 'the liked Deck and Desk fused: the pile is the step, the deck and the changes; the desk holds the rest', bare: true, render: () => <DeckDesk /> },
    { name: 'Fold', axis: 'only the step on the first screen; scroll folds it into a bar and the whole desk rises in', bare: true, render: () => <Fold /> },
    { name: 'Tonight', axis: 'time-first: tonight’s minutes are a ruler you fill, with the stop line on it', bare: true, render: () => <Tonight /> },
    { name: 'Week', axis: 'week-first: seven days, today wide; accepted to-dos land on their day; packs charge underneath', bare: true, render: () => <Week /> },
    { name: 'Lamp', axis: 'the quietest: one sentence lit; everything else behind labelled edges and Plux’s bubble', bare: true, render: () => <Lamp /> },
  ],
}
