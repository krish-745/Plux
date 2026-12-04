/*
 * Plan round 3: the working pieces every variant carries. Each is a real flow on the shared store
 * (fixtures/plan.ts), so a move made in one variant shows in the others and survives a reload.
 * Variants differ in concept and navigation; these keep the feature set identical across them.
 */
import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'
import { Dots, Plux } from '../kit'
import {
  addBack, BAND_WORD, card, holdsUp, courseBy, DEEP, EXAMS, FACTS, fitBand, GOAL, GOALS, INTEREST_STEP, NEXT_GOAL, overrideLine,
  PAPERS, PEEK, PROBE, probeOutcome, PROOF_WORD, RADAR_WHY, resetPlan, runway, setLead, setPlan, SKIPS, skipWhy, SLOTS,
  SPRINT, TERMS, TERMS_LEFT, undoAddBack, usePlan, versionsOf, weekMinutes, weekOf, type Diff, type PCard, type Proof,
} from '../fixtures/plan'

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ')

/* ── Toasts: every move says what changed, with one way back ── */
type T = { k: number; msg: string; act?: string; fn?: () => void }
let toasts: T[] = []
const tsubs = new Set<() => void>()
export function toast(msg: string, act?: string, fn?: () => void) {
  const t = { k: Date.now() + Math.random(), msg, act, fn }
  toasts = [...toasts.slice(-1), t]
  tsubs.forEach((f) => f())
  setTimeout(() => { toasts = toasts.filter((x) => x !== t); tsubs.forEach((f) => f()) }, 6500)
}
export function Toasts() {
  const [, set] = useState(0)
  useEffect(() => { const f = () => set((n) => n + 1); tsubs.add(f); return () => { tsubs.delete(f) } }, [])
  return (
    <div className="pp-toasts" role="status">
      {toasts.map((t) => (
        <div key={t.k} className="pp-toast">
          <span>{t.msg}</span>
          {t.act && <button className="btn sec sm" onClick={() => { t.fn?.(); toasts = toasts.filter((x) => x !== t); tsubs.forEach((f) => f()) }}>{t.act}</button>}
        </div>
      ))}
    </div>
  )
}

/* ── A sheet over the variant, from the side it was opened ── */
export function Sheet({ title, onClose, children, side = 'right', wide }: { title: ReactNode; onClose: () => void; children: ReactNode; side?: 'right' | 'left'; wide?: boolean }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return (
    <>
      <div className="pp-scrim" onClick={onClose} />
      <aside className={cx('pp-sheet', side === 'left' && 'left', wide && 'wide')} aria-label={typeof title === 'string' ? title : 'Detail'}>
        <header className="row between"><span className="h2">{title}</span><button className="btn sec sm" onClick={onClose}>Close</button></header>
        <div className="pp-sheet-body">{children}</div>
      </aside>
    </>
  )
}

/* ── The card object: proof state in words, strength dots, the honest radar tag ── */
export function CardObj({ c, w = 120, sel, dim, onClick, badge, here, radar }: { c: PCard; w?: number; sel?: boolean; dim?: boolean; onClick?: () => void; badge?: ReactNode; here?: boolean; radar?: boolean }) {
  return (
    <button className={cx('pp-card', sel && 'sel', dim && 'dim', here && 'here')} data-p={c.p} style={{ ['--cw' as string]: `${w}px` }} onClick={onClick} aria-label={`${c.t}: ${PROOF_WORD[c.p]}`}>
      <span className="pp-art" aria-hidden />
      <span className="pp-ct">{c.t}</span>
      <span className="row" style={{ ['--g' as string]: '6px' }}><span className="pp-cs grow">{PROOF_WORD[c.p]}</span><Dots n={c.n} /></span>
      {radar && <span className="pp-radar" title={RADAR_WHY[c.radar]}>{c.radar}</span>}
      {badge && <span className="pp-badge">{badge}</span>}
    </button>
  )
}
export const ProofKey = () => (
  <span className="pp-key">{(['new', 'progress', 'shaky', 'proven'] as Proof[]).map((p) => <span key={p} data-p={p}><i />{PROOF_WORD[p]}</span>)}</span>
)

/* ── A card opened: evidence, what it stands on, what it holds up, practise ── */
export function CardDetail({ id }: { id: string }) {
  const c = card(id)
  if (!c) return null
  const course = c.course ? courseBy(c.course) : null
  const on = (c.needs ?? []).map(card).filter(Boolean) as PCard[]
  const up = holdsUp(c.id)
  return (
    <div className="col" style={{ ['--g' as string]: '16px' }}>
      <div className="row" style={{ ['--g' as string]: '16px', alignItems: 'flex-start' }}>
        <CardObj c={c} w={132} />
        <div className="col grow" style={{ ['--g' as string]: '6px' }}>
          <span className="h3">{PROOF_WORD[c.p]}</span>
          <span className="s soft">{c.ev}</span>
          <span className="pp-radar static" title={RADAR_WHY[c.radar]}>{c.radar}</span>
          <span className="c">{RADAR_WHY[c.radar]}</span>
          {course && <span className="c">Taught in {course.code} {course.t}, {course.term}</span>}
        </div>
      </div>
      <div className="pp-links">
        <div><span className="c">Stands on</span>{on.length ? on.map((x) => <b key={x.id}>{x.t} · {PROOF_WORD[x.p]}</b>) : <b className="faint">Nothing first</b>}</div>
        <div><span className="c">Holds up</span>{up.length ? up.map((x) => <b key={x.id}>{x.t}</b>) : <b className="faint">Nothing yet</b>}</div>
      </div>
      <div className="row" style={{ ['--g' as string]: '8px' }}>
        <button className="btn pri" onClick={() => toast(`Opens the Board on ${c.t}, 10 minutes`)}>Practise · 10 min</button>
        {c.p !== 'proven' && <button className="btn sec" onClick={() => toast(`A 3-question check on ${c.t}. Pass it and the card is proven.`)}>I know this</button>}
      </div>
    </div>
  )
}

/* ── Today: by the time you have ── */
export function TimeStep({ compact }: { compact?: boolean }) {
  const s = usePlan()
  const slot = SLOTS.find((x) => x.m === s.mins)!
  return (
    <div className={cx('pp-step', compact && 'compact')}>
      <div className="row" style={{ ['--g' as string]: '6px' }} role="radiogroup" aria-label="How long have you got">
        {SLOTS.map((x) => <button key={x.m} role="radio" aria-checked={x.m === s.mins} className="chip" data-on={x.m === s.mins ? '' : undefined} onClick={() => setPlan(() => ({ mins: x.m }))}>{x.m} min</button>)}
        <span className="c">{slot.when}</span>
      </div>
      <span className={compact ? 'h3' : 'h2'}>{slot.t}</span>
      {!compact && <span className="s soft">{slot.why}</span>}
      <button className="btn pri" style={{ alignSelf: 'flex-start' }} onClick={() => toast(`Opens the Board: ${slot.t}`)}>Start</button>
    </div>
  )
}

/* ── This week: the budget, the sprint, each day's sessions ── */
export function Budget() {
  const s = usePlan()
  const m = weekMinutes(s)
  return (
    <div className="pp-budget" role="img" aria-label={`${(m / 60).toFixed(1)} of 5 hours planned this week`}>
      <span className="pp-budget-bar"><i style={{ width: `${Math.min(100, (m / 300) * 100)}%` }} /></span>
      <span className="c num">{(m / 60).toFixed(1)} of 5 h planned</span>
    </div>
  )
}
export const SprintNote = () => (
  <div className="pp-sprint"><span className="tag">Sprint</span><div className="col" style={{ ['--g' as string]: '2px' }}><b className="s">{SPRINT.exam}, {SPRINT.days} days</b><span className="c">{SPRINT.line}</span></div></div>
)
export function WeekDays({ vertical }: { vertical?: boolean }) {
  const s = usePlan()
  return (
    <ol className={cx('pp-week', vertical && 'vertical')}>
      {weekOf(s).map((d, i) => (
        <li key={d.d} data-now={i === 0 ? '' : undefined}>
          <span className="row between"><b className="s">{d.d}</b><span className="c">{d.date}</span></span>
          {d.s.length ? d.s.map((x, j) => (
            <span key={j} className={cx('pp-sess', x.added && 'added')} data-k={x.kind} style={{ ['--m' as string]: x.m }} title={`${x.t}, ${x.m} min, ${x.kind}`}>
              <b>{x.t}</b><span>{x.m} min{x.kind === 'sprint' ? ' · sprint' : x.kind === 'review' ? ' · review' : x.added ? ' · added back' : ''}</span>
            </span>
          )) : <span className="c faint">Free</span>}
        </li>
      ))}
    </ol>
  )
}

/* ── Semesters (T042 part 1): every term, its courses, a course's topics ── */
export function Semesters({ only, onCard }: { only?: string[]; onCard?: (id: string) => void }) {
  const [open, setOpen] = useState<string | null>(null)
  const s = usePlan()
  const terms = TERMS.filter((t) => !only || only.includes(t.n))
  const lastWithCourses = versionsOf(s).filter((v) => v.diff?.courses.length).pop()
  return (
    <div className="pp-terms">
      {terms.map((t) => (
        <section key={t.n} className="pp-term" data-state={t.state}>
          <header className="row between">
            <span className="row" style={{ ['--g' as string]: '8px' }}><b className="h3">{t.n}</b>{t.state === 'now' && <span className="tag">Now</span>}</span>
            <span className="c num">{t.when} · {t.courses.reduce((a, c) => a + c.cr, 0)} credits{t.spi ? ` · SPI ${t.spi}` : ''}</span>
          </header>
          <ul>
            {t.courses.map((c) => {
              const moved = lastWithCourses?.diff?.courses.find((x) => x.code === c.code && x.term === t.n)
              return (
                <li key={c.code}>
                  <button className="pp-course" aria-expanded={open === c.code} onClick={() => setOpen(open === c.code ? null : c.code)}>
                    <span className="num c">{c.code}</span><b className="s grow">{c.t}</b>
                    <span className="tag">{c.kind}</span><span className="c num">{c.cr} cr</span>
                    {moved && <span className="pp-delta" data-k={moved.kind}>{moved.kind === 'added' ? 'Moved here' : 'Moved out'}</span>}
                  </button>
                  {open === c.code && (
                    <div className="pp-topics">
                      <span className="c">All {c.topics.length} topics</span>
                      <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{c.topics.map((x) => <span key={x} className="tag">{x}</span>)}</div>
                      {c.cards?.length ? <div className="row wrap" style={{ ['--g' as string]: '6px' }}><span className="c">Feeds your cards:</span>{c.cards.map((id) => <button key={id} className="chip line" onClick={() => onCard?.(id)}>{card(id)?.t}</button>)}</div> : null}
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </div>
  )
}

/* ── CPI runway (OUT-14): worked out by code from the student's numbers ── */
export function Runway({ bare }: { bare?: boolean }) {
  const s = usePlan()
  const r = runway(s.cpi, s.done, s.target)
  const num = (k: 'cpi' | 'done' | 'target', min: number, max: number) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const v = Number(e.target.value)
    if (Number.isFinite(v)) setPlan(() => ({ [k]: Math.min(max, Math.max(min, v)) }) as Partial<typeof s>)
  }
  return (
    <section className={cx('pp-runway', bare && 'bare')}>
      <div className="row wrap" style={{ ['--g' as string]: '12px' }}>
        <label className="pp-in">CPI now<input type="number" step={0.01} value={s.cpi} onChange={num('cpi', 0, 10)} /></label>
        <label className="pp-in">Credits done<input type="number" step={1} value={s.done} onChange={num('done', 0, 300)} /></label>
        <label className="pp-in">Target<input type="number" step={0.1} value={s.target} onChange={num('target', 0, 10)} /></label>
      </div>
      {r.reachable ? (
        <>
          <p className="h3">{r.already ? `You’re there. ${r.need.toFixed(2)} a term keeps it.` : `${r.need.toFixed(2)} SPI a term gets you to ${s.target}.`}</p>
          <ol className="pp-run-bars">{TERMS_LEFT.map((t) => <li key={t.n} style={{ ['--h' as string]: r.need / 10 }}><span><b className="num">{r.need.toFixed(1)}</b></span><small>{t.n}</small><small className="faint">{t.credits} cr</small></li>)}</ol>
        </>
      ) : (
        <p className="h3">Not reachable. Even 10 in every term ends at {r.best.toFixed(2)}. A target of {Math.floor(r.best * 10) / 10} is.</p>
      )}
      <p className="c">Worked out by code from your numbers. The same in every term, the gentlest path.</p>
    </section>
  )
}

/* ── Exam view (EXM-03): what the paper asks, by count, with your proof word ── */
export function ExamAsks({ start = 'os' }: { start?: string }) {
  const [id, setId] = useState(start)
  const p = PAPERS.find((x) => x.id === id)!
  const top = Math.max(...p.topics.map((t) => t.n))
  return (
    <div className="pp-exam">
      <div className="row" style={{ ['--g' as string]: '6px' }}>{PAPERS.map((x) => <button key={x.id} className="chip" data-on={x.id === id ? '' : undefined} onClick={() => setId(x.id)}>{x.t}</button>)}</div>
      {p.papers < 3 ? (
        <div className="ghost col" style={{ ['--g' as string]: '8px' }}>
          <span className="s">We have too few dated {p.t} papers to count topics yet. Counts show from three.</span>
          <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => toast('Opens the Arena with DS practice rounds')}>Practise in the Arena</button>
        </div>
      ) : (
        <>
          <ol className="pp-asks">
            {p.topics.map((t) => {
              const c = t.card ? card(t.card) : null
              return (
                <li key={t.t} style={{ ['--w' as string]: t.n / top }}>
                  <span className="col" style={{ ['--g' as string]: '0' }}><b className="s">{t.t}</b><span className="c num">in {t.n} of {p.papers} papers · {t.years.join(', ')}</span></span>
                  <span className="pp-ask-bar"><i /></span>
                  <span className="c" data-p={c?.p ?? 'new'}>You: {c ? PROOF_WORD[c.p] : 'Not started'}</span>
                </li>
              )
            })}
          </ol>
          {p.once > 0 && <p className="c">One more topic was asked once. We only count a topic from two papers.</p>}
          <div className="row" style={{ ['--g' as string]: '12px' }}>
            <button className="btn pri" onClick={() => toast(`Opens a ${p.mins}-minute ${p.t} mock in its format, past-paper questions first`)}>Mock this paper</button>
            <span className="c">{p.mins} minutes. Counts are what was asked, never what will be.</span>
          </div>
        </>
      )}
    </div>
  )
}
export const ExamFlags = ({ onOpen }: { onOpen: (paper: string | null) => void }) => (
  <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{EXAMS.map((e) => <button key={e.t} className="chip line" onClick={() => onOpen(e.paper)}>{e.t} · {e.when}</button>)}</div>
)

/* ── Goals: interest beside evidence, never merged; the override and its cost; deep maps ── */
export function GoalSignals({ onProbe, compact }: { onProbe: () => void; compact?: boolean }) {
  const s = usePlan()
  const lead = GOALS.find((g) => g.id === s.lead)!
  const ordered = [lead, ...GOALS.filter((g) => g.id !== s.lead)]
  return (
    <div className="col" style={{ ['--g' as string]: '16px' }}>
      <div className="pp-ask">
        <Plux size={28} />
        <span className="s grow">Your interest in {PROBE.goalT} is ahead of your evidence. Want to test it with a two-week probe? Nothing moves until you decide.</span>
        <button className="btn sec sm" onClick={onProbe}>{Object.keys(s.probe).length ? 'Continue the probe' : 'Start the probe'}</button>
      </div>
      <ol className={cx('pp-goals', compact && 'compact')}>
        {ordered.map((g, i) => {
          const band = fitBand(g)
          const over = i === 0 ? overrideLine(g) : null
          return (
            <li key={g.id} className="pp-goal">
              <header className="row between"><b className="h3">{g.t}</b>{i === 0 ? <span className="tag">You lead with this</span> : <button className="btn txt" onClick={() => { setLead(g.id); toast(`${g.t} is your lead goal. The plan moved; see what changed in History.`, 'Undo', () => setLead(lead.id)) }}>Lead with this</button>}</header>
              <div className="pp-two">
                <div><span className="c">Interest</span><span className="pp-steps">{[1, 2, 3].map((n) => <i key={n} data-on={n <= INTEREST_STEP[g.interest] ? '' : undefined} />)}</span><b className="s">{g.interest}</b>{!compact && <span className="c">{g.why}</span>}</div>
                <div><span className="c">Evidence</span><span className="bar"><i style={{ width: `${(g.proven / g.of) * 100}%` }} /></span><b className="s">{g.proven} of {g.of} cards proven</b>{!compact && <span className="c">{BAND_WORD[band]}{g.coverage != null ? ` (${Math.round(g.coverage * 100)}%)` : ''}</span>}</div>
              </div>
              {over && <p className="c">{over} Your call.</p>}
            </li>
          )
        })}
      </ol>
      <p className="c">Interest and evidence stay apart. There’s no single fit score, and the goal is always yours to keep.</p>
    </div>
  )
}
export function DeepMaps({ start }: { start?: string }) {
  const [id, setId] = useState<string | null>(start ?? null)
  const m = DEEP.find((d) => d.id === id)
  return (
    <div className="col" style={{ ['--g' as string]: '12px' }}>
      <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{DEEP.map((d) => <button key={d.id} className="chip" data-on={d.id === id ? '' : undefined} onClick={() => setId(d.id === id ? null : d.id)}>{d.t}</button>)}</div>
      {m ? (
        <div className="pp-deep">
          <span className="s soft">{m.aim}{m.shares.length ? ` · shares ${m.shares.map((x) => card(x)?.t).join(', ')} with your plan` : ' · shares nothing with your plan yet'}</span>
          <ol>
            {m.stretches.map((st) => (
              <li key={st.t}><b className="s">{st.t}</b>{st.stops.map((x) => <span key={x.t} className="pp-stop"><i />{x.t}<span className="c">{x.how}</span></span>)}</li>
            ))}
            <li className="mock"><b className="s">Goal mock</b><span className="c">{m.mock}</span></li>
          </ol>
          {m.note && <span className="c">{m.note}</span>}
          <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => toast(`${m.t} opens as a side journey. Your lead goal stays.`)}>Explore {m.t} as a side journey</button>
        </div>
      ) : <span className="c">Pick one to see its stops and how each is proven.</span>}
    </div>
  )
}

/* ── The probe sprint (IVE-03, R-342): predict, then check, prediction beside the result ── */
export function Probe() {
  const s = usePlan()
  const firstOpen = PROBE.skills.findIndex((k) => !isDone(s.probe[k.id]))
  const [at, setAt] = useState(firstOpen === -1 ? PROBE.skills.length : firstOpen)
  const k = PROBE.skills[at]
  const rec = k ? s.probe[k.id] ?? { answers: [null, null, null] } : null
  const scores = PROBE.skills.map((x) => score(s.probe[x.id], x.id))
  const put = (patch: Partial<{ pred: number; answers: (number | null)[] }>) => k && setPlan((st) => ({ probe: { ...st.probe, [k.id]: { ...(st.probe[k.id] ?? { answers: [null, null, null] }), ...patch } } }))
  return (
    <div className="pp-probe">
      <p className="s">{PROBE.why}</p>
      <p className="c">{PROBE.band}</p>
      <ol className="pp-probe-steps">
        {PROBE.skills.map((x, i) => {
          const r = s.probe[x.id]
          return (
            <li key={x.id}>
              <button className={cx(i === at && 'on')} onClick={() => setAt(i)}>
                <b className="s">{x.t}</b>
                <span className="c num">{isDone(r) ? `Predicted ${r!.pred} · got ${score(r, x.id)}` : r?.pred != null ? `Predicted ${r.pred} · checking` : 'Not started'}</span>
              </button>
            </li>
          )
        })}
        <li><button className={cx(at === PROBE.skills.length && 'on')} onClick={() => setAt(PROBE.skills.length)}><b className="s">Outcome</b><span className="c">{scores.every((x) => x != null) ? 'Ready' : 'After the checks'}</span></button></li>
      </ol>
      {k && rec && (
        <div className="pp-probe-body">
          {rec.pred == null ? (
            <div className="col" style={{ ['--g' as string]: '10px' }}>
              <span className="h3">Before the check: how many of 3 will you get on {k.t}?</span>
              <div className="row" style={{ ['--g' as string]: '6px' }}>{[0, 1, 2, 3].map((n) => <button key={n} className="chip" onClick={() => put({ pred: n })}>{n} of 3</button>)}</div>
              <span className="c">Your guess is kept and shown beside the result. It changes nothing else.</span>
            </div>
          ) : !isDone(rec) ? (
            <div className="col" style={{ ['--g' as string]: '14px' }}>
              <span className="c">You predicted {rec.pred} of 3. Answer all three.</span>
              {k.qs.map((q, qi) => (
                <div key={qi} className="col" style={{ ['--g' as string]: '6px' }}>
                  <b className="s">{qi + 1}. {q.q}</b>
                  <div className="row wrap" style={{ ['--g' as string]: '6px' }}>{q.opts.map((o, oi) => <button key={o} className="chip" data-on={rec.answers[qi] === oi ? '' : undefined} onClick={() => { const a = [...rec.answers]; a[qi] = oi; put({ answers: a }) }}>{o}</button>)}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="pp-vs">
              <div><span className="c">You predicted</span><b className="d2 num">{rec.pred}</b><span className="c">of 3</span></div>
              <div><span className="c">You got</span><b className="d2 num">{score(rec, k.id)}</b><span className="c">of 3</span></div>
              <div className="col" style={{ ['--g' as string]: '8px' }}>
                <span className="s soft">{k.qs.map((q, qi) => `${qi + 1}: ${rec.answers[qi] === q.a ? 'right' : `the answer was “${q.opts[q.a]}”`}`).join(' · ')}</span>
                {at < PROBE.skills.length && <button className="btn pri sm" style={{ alignSelf: 'flex-start' }} onClick={() => setAt(at + 1)}>Next check</button>}
              </div>
            </div>
          )}
        </div>
      )}
      {!k && (
        scores.every((x) => x != null) ? (
          <div className="pp-probe-body col" style={{ ['--g' as string]: '10px' }}>
            <span className="c">Fixture result, scored from your answers against the band set before you started.</span>
            <ol className="pp-vs-list">{PROBE.skills.map((x) => <li key={x.id}><b className="s grow">{x.t}</b><span className="c num">predicted {s.probe[x.id]!.pred}</span><b className="num">got {score(s.probe[x.id], x.id)}</b></li>)}</ol>
            <span className="h2">{probeOutcome(scores as number[]).word}</span>
            <span className="s soft">{probeOutcome(scores as number[]).line}</span>
            <div className="row" style={{ ['--g' as string]: '8px' }}>
              <button className="btn pri sm" onClick={() => toast('Kept as is. Your lead goal stays; the probe is in History.')}>Keep my plan</button>
              <button className="btn sec sm" onClick={() => setPlan(() => ({ probe: {} }))}>Run it again</button>
            </div>
          </div>
        ) : <span className="c">Finish the three checks to see the outcome.</span>
      )}
    </div>
  )
}
type Rec = { pred?: number; answers: (number | null)[] }
const isDone = (r?: Rec) => !!r && r.pred != null && r.answers.every((a) => a != null)
/** Right answers against that skill's key; null until all three are answered */
function score(r: Rec | undefined, id: string) {
  const sk = PROBE.skills.find((x) => x.id === id)
  if (!sk || !isDone(r)) return null
  return r!.answers.reduce<number>((a, ans, i) => a + (ans === sk.qs[i]!.a ? 1 : 0), 0)
}

/* ── Past the cup: the facts, the letter, left out on purpose, the peek, the 404 ── */
export function Cup({ v = GOAL.ready, size = 96 }: { v?: number; size?: number }) {
  const id = `ppcup${size}`
  return (
    <svg width={size} height={size * 1.1} viewBox="0 0 100 110" aria-label={`Cup, ${v}% full`}>
      <defs><clipPath id={id}><path d="M22 12 H78 V40 C78 62 64 72 50 72 C36 72 22 62 22 40 Z" /></clipPath></defs>
      <rect x={0} y={12 + 60 * (1 - v / 100)} width={100} height={60} fill="var(--w-4)" clipPath={`url(#${id})`} />
      <path d="M22 12 H78 V40 C78 62 64 72 50 72 C36 72 22 62 22 40 Z M22 20 H10 C10 38 16 46 24 48 M78 20 H90 C90 38 84 46 76 48 M50 72 V88 M34 98 H66 L62 88 H38 Z" fill="none" stroke="var(--w-text)" strokeWidth={3.5} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}
export function Facts() {
  const [open, setOpen] = useState(false)
  return (
    <div className="col" style={{ ['--g' as string]: '8px' }}>
      <button className="btn txt" style={{ paddingLeft: 0, alignSelf: 'flex-start' }} aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'Hide' : 'Three things about the job'}</button>
      {open && <ul className="col" style={{ ['--g' as string]: '6px' }}>{FACTS.map((f) => <li key={f.t} className="s">{f.t} <span className="c">{f.src ? `Source: ${f.src}` : 'Fun fact, unsourced'}</span></li>)}</ul>}
    </div>
  )
}
export function Letter() {
  const s = usePlan()
  const [edit, setEdit] = useState(false)
  const [draft, setDraft] = useState(s.letter)
  if (edit || !s.letter) {
    return (
      <form className="pp-letter" onSubmit={(e) => { e.preventDefault(); setPlan(() => ({ letter: draft.trim() })); setEdit(false); toast('Kept. It waits for you at the cup.') }}>
        <label className="c" htmlFor="pp-letter">One line to future you, for when the cup is full</label>
        <span className="row" style={{ ['--g' as string]: '8px' }}><input id="pp-letter" value={draft} maxLength={140} onChange={(e) => setDraft(e.target.value)} placeholder="Future me: …" /><button className="btn pri sm" disabled={!draft.trim()}>Keep it</button></span>
      </form>
    )
  }
  return (
    <blockquote className="pp-letter">
      <p className="b">{s.letter}</p>
      <span className="c">You wrote this when you started. <button className="btn txt" onClick={() => (setDraft(s.letter), setEdit(true))}>Change it</button></span>
    </blockquote>
  )
}
export function LeftOut({ onSee }: { onSee?: (v: number) => void }) {
  const s = usePlan()
  return (
    <section className="col" style={{ ['--g' as string]: '8px' }}>
      <span className="h3">Left out on purpose</span>
      <span className="c">Your goal doesn’t need these. Course topics are never cut, only made lighter.</span>
      <ul className="col" style={{ ['--g' as string]: '6px' }}>
        {SKIPS.map((x) => s.added.includes(x.id) ? (
          <li key={x.id} className="pp-skip back"><span className="col grow" style={{ ['--g' as string]: '0' }}><b className="s">{x.t}</b><span className="c">Back on your trail: {x.mins} min on Thursday, in the first stretch</span></span><button className="btn txt" onClick={() => undoAddBack(x.id)}>Undo</button></li>
        ) : (
          <li key={x.id} className="pp-skip"><span className="col grow" style={{ ['--g' as string]: '0' }}><b className="s">{x.t}</b><span className="c">{skipWhy(x)}</span></span>
            <button className="btn sec sm" onClick={() => { const v = addBack(x.id); toast(`${x.t} is back: ${x.mins} min on Thursday. Plan v${v}.`, onSee && v ? 'See what changed' : 'Undo', () => (onSee && v ? onSee(v) : undoAddBack(x.id))) }}>Add it back</button></li>
        ))}
      </ul>
    </section>
  )
}
export function Peek() {
  return (
    <section className="pp-peek">
      <span className="h3">A peek, not a plan</span>
      <ol>{PEEK.map((t) => <li key={t} className="s"><i />{t}</li>)}</ol>
      <div className="pp-404"><b className="d2 num">404</b><span className="s">You’re on your own from here.</span><button className="btn txt" onClick={() => toast(`${NEXT_GOAL} opens as your next goal once this cup is full`)}>Next: {NEXT_GOAL}</button></div>
    </section>
  )
}
export function CupEnd({ onSee, size = 96 }: { onSee?: (v: number) => void; size?: number }) {
  return (
    <div className="pp-end">
      <div className="col" style={{ alignItems: 'center', ['--g' as string]: '6px' }}>
        <Cup size={size} />
        <b className="h2">{GOAL.t}</b>
        <span className="c num">{GOAL.ready}% ready now · likely {GOAL.likely[0]}–{GOAL.likely[1]}% by {GOAL.by}</span>
        <Facts />
      </div>
      <Letter />
      <LeftOut onSee={onSee} />
      <Peek />
    </div>
  )
}

/* ── Versions (PLAN-06, T042 part 2): checkpoints, and what moved from one to the next ── */
export function DiffView({ d, compact }: { d: Diff; compact?: boolean }) {
  return (
    <div className={cx('pp-diff', compact && 'compact')}>
      <div><span className="c">This week</span>{d.week.length ? d.week.map((w) => <span key={w.t + w.kind} className="pp-dl" data-k={w.kind}><i>{w.kind === 'added' ? '+' : w.kind === 'removed' ? '−' : '↔'}</i>{w.t}<span className="c num">{w.kind === 'resized' ? `${w.from} → ${w.to} min` : w.kind === 'added' ? `${w.to} min` : `${w.from} min`}</span></span>) : <span className="c faint">No topics moved</span>}</div>
      <div><span className="c">Minutes and budget</span><span className="pp-dl num">{d.minutes[0]} → {d.minutes[1]} min planned</span><span className="pp-dl num">{d.budget[0]} → {d.budget[1]} min a week</span></div>
      <div><span className="c">Semester courses</span>{d.courses.length ? d.courses.map((c) => <span key={c.term + c.code + c.kind} className="pp-dl" data-k={c.kind}><i>{c.kind === 'added' ? '+' : '−'}</i>{c.term}: {c.code} {c.t}</span>) : <span className="c faint">No course changes</span>}</div>
      {d.goal && <div><span className="c">Goal</span><span className="pp-dl">{d.goal[0]} → {d.goal[1]}</span></div>}
    </div>
  )
}
export function Versions({ focus, layout = 'list' }: { focus?: number; layout?: 'list' | 'rail' }) {
  const s = usePlan()
  const all = versionsOf(s)
  const [b, setB] = useState(focus ?? all[all.length - 1]!.v)
  const cur = all.find((x) => x.v === b) ?? all[all.length - 1]!
  return (
    <div className={cx('pp-vers', layout)}>
      <ol className="pp-checks">
        {[...all].reverse().map((x) => (
          <li key={x.v}>
            <button className={cx(x.v === cur.v && 'on')} onClick={() => setB(x.v)}>
              <span className="pp-vdot" aria-hidden /><span className="col grow" style={{ ['--g' as string]: '2px' }}><b className="s">v{x.v} · {x.why}</b><span className="c">{x.when} · by {x.by}</span></span>
            </button>
          </li>
        ))}
      </ol>
      <div className="pp-vcmp">
        <span className="h3">{cur.v > 1 ? `v${cur.v - 1} → v${cur.v}` : 'v1, where it started'}</span>
        <span className="c">Based on: {cur.why}{cur.said ? `. You said ${cur.said}` : ''}</span>
        {cur.diff ? <DiffView d={cur.diff} /> : <span className="c">The first plan: 8 hours a week, 12 cards, 6 semesters.</span>}
        {s.extra.length > 0 && <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => { resetPlan(); toast('Sample reset: your changes are cleared.') }}>Reset the sample</button>}
      </div>
    </div>
  )
}

/* ── Journeys (PLAN-01): one tab per open journey ── */
export function JourneyTabs() {
  const [on, setOn] = useState('sde')
  return <div className="row" style={{ ['--g' as string]: '4px' }}>{[{ id: 'sde', t: 'Backend engineer' }, { id: 'pm', t: 'Product, exploring' }].map((j) => <button key={j.id} className="chip" data-on={on === j.id ? '' : undefined} onClick={() => { setOn(j.id); if (j.id === 'pm') toast('Product is a side journey: 12% ready. Your plan still leads with Backend.') }}>{j.t}</button>)}</div>
}

export const Gap = ({ h = 16 }: { h?: number }) => <div style={{ height: h } as CSSProperties} />
