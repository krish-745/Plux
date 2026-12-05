/* Admin wire panels. Each reads the one live snapshot in admin-model.ts; none of them owns state. */
import { useMemo, useState, type ReactNode } from 'react'
import { PROOF_WORD } from '@/base/journey'
import { PRESETS, TRUSTS, filterBank, type DiffKind, type PlanSnap, type PresetResult, type Trust } from '@/mvp/adminLab'
import { BANK, BASELINES, CALLS, EFFORTS, HELD_OUT, MODELS, ORACLE_LINE, SUITES, passes, ratchet, sampleGrid, winner, type CallId } from '@/mvp/evalLab'
import { CASES, CATALOGUE, QUEUE_SEED, STUDENTS, WEEKS_LEFT, editable, type Admin, type Check, type GoalPick } from './admin-model'

export const Fx = ({ t = 'Fixture' }: { t?: string }) => <span className="ad-fx">{t}</span>
const cx = (...c: (string | false | undefined)[]) => c.filter(Boolean).join(' ')
export const Sec = ({ t, aside, children, id }: { t: string; aside?: ReactNode; children: ReactNode; id?: string }) => (
  <section className="ad-sec" id={id}>
    <header className="row between">
      <h2 className="h2">{t}</h2>
      {aside}
    </header>
    {children}
  </section>
)

/* ── the snapshot editor: score, hours and goal are inputs ── */
export function Snapshot({ a, dense }: { a: Admin; dense?: boolean }) {
  const { s, set, p, snap, seedSnap } = a
  const edited = Object.keys(s.scores).length
  return (
    <div className={cx('ad-snap', dense && 'dense')}>
      <div className="ad-fields">
        <label className="ad-field">
          <span className="k">Student</span>
          <select value={s.persona} onChange={(e) => set(() => ({ persona: e.target.value as 'sde' | 'pm', scores: {}, goal: e.target.value === 'sde' ? 'pm' : 'sde' }))}>
            {STUDENTS.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}: {x.goal}
              </option>
            ))}
          </select>
        </label>
        <label className="ad-field narrow">
          <span className="k">Study hours a week</span>
          <input type="number" min={1} max={30} value={s.hours} onChange={(e) => set(() => ({ hours: Math.max(1, Math.min(30, Number(e.target.value) || 1)) }))} />
        </label>
        <label className="ad-field">
          <span className="k">Goal to switch to (case 7)</span>
          <select value={s.goal} onChange={(e) => set(() => ({ goal: e.target.value as GoalPick }))}>
            {STUDENTS.map((x) => (
              <option key={x.id} value={x.id}>
                {x.goal}
                {x.id === s.persona ? ' (current)' : ''}
              </option>
            ))}
            <option value="higher">Higher studies (no sample plan)</option>
          </select>
        </label>
      </div>
      <div className="ad-scores">
        <div className="row between">
          <span className="k">Assessment scores, right of total</span>
          {edited > 0 && (
            <button className="btn txt sm" onClick={() => set(() => ({ scores: {} }))}>
              Clear {edited} {edited === 1 ? 'edit' : 'edits'}
            </button>
          )}
        </div>
        <ul>
          {editable(p).map((k) => {
            const e = s.scores[k.id]
            const t = e ?? { right: k.tally?.right ?? 0, total: k.tally?.total ?? 0 }
            const setT = (right: number, total: number) => set((x) => ({ scores: { ...x.scores, [k.id]: { right: Math.max(0, Math.min(right, total)), total: Math.max(0, total) } } }))
            return (
              <li key={k.id} className={cx(e && 'on')}>
                <span className="s grow">{k.t}</span>
                <input aria-label={`${k.t} right`} type="number" min={0} value={t.right} onChange={(ev) => setT(Number(ev.target.value) || 0, t.total)} />
                <span className="c">of</span>
                <input aria-label={`${k.t} total`} type="number" min={0} value={t.total} onChange={(ev) => setT(t.right, Number(ev.target.value) || 0)} />
                <span className={cx('ad-proof', k.proof)}>{PROOF_WORD[k.proof]}</span>
              </li>
            )
          })}
        </ul>
        <p className="c">A score edit sets the card by the shipped rule (fast-K: 3 right, 75% or better, no hint on the last). Fading comes from the clock.</p>
      </div>
      <div className="ad-snapline row">
        <Plan s={seedSnap} label="Seed" />
        <span className="c">→</span>
        <Plan s={snap} label="Now: edits and clock" />
      </div>
    </div>
  )
}

/* ── a plan in one line ── */
export function Plan({ s, label }: { s: PlanSnap | null; label: string }) {
  if (!s) return <div className="ad-plan none"><span className="k">{label}</span><span className="c">No plan yet</span></div>
  return (
    <div className="ad-plan">
      <span className="k">{label} · v{s.version}</span>
      <div className="row" style={{ ['--g' as string]: '6px' }}>
        <b className="num">{s.readiness}%</b>
        <span className="c">ready</span>
      </div>
      <div className="ad-meter" aria-hidden>
        <i style={{ width: `${s.readiness}%` }} />
      </div>
      <span className="c num">
        {Number.isFinite(s.weeks) ? `${s.weeks} of ${WEEKS_LEFT} weeks` : 'never'} at {s.hours} h · {s.cards.length} cards{s.stashed.length ? ` · ${s.stashed.length} stashed` : ''}
        {s.band ? ` · ${s.band}` : ''}
      </span>
    </div>
  )
}

const KIND: Record<DiffKind, string> = { proven: 'Proven', slipped: 'Slipped', added: 'Added', removed: 'Removed', earlier: 'Earlier', stashed: 'Stashed', course: 'Course', support: 'Support' }
export function Diff({ r }: { r: PresetResult }) {
  if (!r.rows.length) return <p className="c">No card changed.</p>
  return (
    <table className="ad-table">
      <tbody>
        {r.rows.map((x, i) => (
          <tr key={i}>
            <td><span className={cx('ad-kind', x.kind)}>{KIND[x.kind]}</span></td>
            <td className="s">{x.t}</td>
            <td className="c">{x.line}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function Checks({ c }: { c: Check[] }) {
  return (
    <ul className="ad-checks">
      {c.map((x) => (
        <li key={x.t} data-pass={x.pass ? '' : undefined} title={x.why}>
          <i aria-hidden />
          <span className="s">{x.t}</span>
          <span className="c">{x.why}</span>
        </li>
      ))}
    </ul>
  )
}

export function ChangeCard({ r, a }: { r: PresetResult; a: Admin }) {
  const sentAs = a.s.sent.find((c) => c.title === r.card.title && c.source === `Admin edit: ${r.edit}` && !c.undone)
  return (
    <div className="ad-card" data-tier={r.card.tier}>
      <div className="row between">
        <span className="k">What the student sees · tier {r.card.tier} · {r.card.state === 'applied' ? 'applied' : 'asks first'}</span>
      </div>
      <p className="h3">{r.card.title}</p>
      <p className="s soft">{r.card.why}</p>
      <p className="c">Source: Admin edit, “{r.edit}”</p>
      {r.after.options && (
        <div className="row wrap" style={{ ['--g' as string]: '6px' }}>
          {r.after.options.map((o) => (
            <span key={o} className="chip line">{o}</span>
          ))}
        </div>
      )}
      <div className="row">
        {sentAs ? (
          <>
            <span className="c">Sent to the sample record.</span>
            <button className="btn sec sm" onClick={() => a.undo(sentAs.id)}>Undo</button>
          </>
        ) : (
          <button className="btn pri sm" onClick={() => a.send(r)}>Send the change card</button>
        )}
      </div>
    </div>
  )
}

/** One result: before beside after, the diff, the reasons, the five checks, the card. */
export function Result({ r, checks, a, compact }: { r: PresetResult; checks: Check[]; a: Admin; compact?: boolean }) {
  return (
    <div className={cx('ad-result', compact && 'compact')}>
      <p className="s"><b>Edit:</b> {r.edit}</p>
      <div className="row ad-ba">
        <Plan s={r.before} label="Before" />
        <span className="c">→</span>
        <Plan s={r.after} label="After" />
      </div>
      {r.after.infeasible && <p className="ad-warn s">{r.after.infeasible}</p>}
      <Diff r={r} />
      {!compact && (
        <ul className="ad-reasons">
          {r.reasons.map((x, i) => (
            <li key={i} className="s soft">{x}</li>
          ))}
        </ul>
      )}
      <Checks c={checks} />
      <ChangeCard r={r} a={a} />
    </div>
  )
}

/* ── the six presets (R-053), kept ── */
export function Presets({ a }: { a: Admin }) {
  const [id, setId] = useState<(typeof PRESETS)[number]['id']>('down')
  const out = a.preset(id)
  const sc = a.scoreCase()
  const [mine, setMine] = useState(false)
  return (
    <Sec t="Judge presets" aside={<span className="c">Six behaviour presets, run on the snapshot above</span>}>
      <div className="ad-seg" role="tablist">
        {PRESETS.map((x) => (
          <button key={x.id} role="tab" aria-selected={!mine && id === x.id} onClick={() => (setId(x.id), setMine(false))}>
            {x.t} <span className="c">{x.jdg}</span>
          </button>
        ))}
        <button role="tab" aria-selected={mine} disabled={!sc} onClick={() => setMine(true)} title={sc ? '' : 'Edit a score in the snapshot first'}>
          My score edits
        </button>
      </div>
      {mine && sc ? <Result r={sc.r} checks={sc.checks} a={a} /> : <Result r={out.r} checks={out.checks} a={a} />}
    </Sec>
  )
}

/* ── Adobe's eight cases (T059) ── */
export function Cases({ a, pick, onPick }: { a: Admin; pick?: number; onPick?: (n: number) => void }) {
  const [own, setOwn] = useState(5)
  const n = pick ?? own
  const set = onPick ?? setOwn
  const [cutTo, setCutTo] = useState(3)
  const [course, setCourse] = useState('CS201')
  const all = CASES.map((c) => ({ c, out: a.runCase(c.n, { cutTo, course }) }))
  const cur = all.find((x) => x.c.n === n)!
  const tally = all.reduce((t, x) => ('blocked' in x.out ? { ...t, b: t.b + 1 } : x.out.checks.every((k) => k.pass) ? { ...t, p: t.p + 1 } : { ...t, f: t.f + 1 }), { p: 0, f: 0, b: 0 })
  return (
    <Sec t="Adobe’s eight cases" aside={<span className="c num">{tally.p} pass · {tally.f} fail · {tally.b} blocked</span>}>
      <div className="ad-cases">
        <ol className="ad-caselist">
          {all.map(({ c, out }) => {
            const st = 'blocked' in out ? 'blocked' : out.checks.every((k) => k.pass) ? 'pass' : 'fail'
            return (
              <li key={c.n}>
                <button aria-pressed={n === c.n} onClick={() => set(c.n)}>
                  <span className="num c">{c.n}</span>
                  <span className="s grow">{c.t}</span>
                  <span className={cx('ad-st', st)}>{st === 'pass' ? 'Pass' : st === 'fail' ? 'Fail' : 'Blocked'}</span>
                </button>
              </li>
            )
          })}
        </ol>
        <div className="col">
          <div className="row wrap">
            <span className="k">{cur.c.jdg}</span>
            {cur.c.n === 1 && (
              <label className="ad-inline">
                Cut to <input type="number" min={1} max={30} value={cutTo} onChange={(e) => setCutTo(Math.max(1, Number(e.target.value) || 1))} /> hours a week
              </label>
            )}
            {cur.c.n === 4 && (
              <label className="ad-inline">
                Not offered this term:
                <select value={course} onChange={(e) => setCourse(e.target.value)}>
                  {CATALOGUE.map((c) => (
                    <option key={c.code} value={c.code}>{c.code} {c.t}</option>
                  ))}
                </select>
              </label>
            )}
            {cur.c.n === 7 && <span className="c">Goal comes from the snapshot’s “Goal to switch to”.</span>}
            {cur.c.n === 8 && <span className="c">Asks for 1 hour a week. The planner’s own blocked shape (R-011) isn’t built; this is the hours rule’s infeasibility.</span>}
          </div>
          {'blocked' in cur.out ? (
            <div className="ad-blocked">
              <p className="h3">Blocked</p>
              <p className="s soft">{cur.out.blocked}</p>
            </div>
          ) : (
            <Result r={cur.out.r} checks={cur.out.checks} a={a} />
          )}
        </div>
      </div>
    </Sec>
  )
}

/* ── cases 5 and 6 side by side, one snapshot (T059 split screen) ── */
export function Split({ a }: { a: Admin }) {
  const weak = a.runCase(5, { cutTo: 3, course: 'CS201' })
  const strong = a.runCase(6, { cutTo: 3, course: 'CS201' })
  return (
    <Sec t="Same student, weak beside strong" aside={<span className="c">One snapshot, two edits (cases 5 and 6)</span>}>
      <div className="ad-split">
        {[
          { t: 'Weak score', o: weak },
          { t: 'Strong evidence', o: strong }
        ].map(({ t, o }) => (
          <div key={t} className="col">
            <span className="h3">{t}</span>
            {'blocked' in o ? <p className="c">{o.blocked}</p> : <Result r={o.r} checks={o.checks} a={a} compact />}
          </div>
        ))}
      </div>
    </Sec>
  )
}

/* ── the clock (R-036) ── */
export function Clock({ a, slim }: { a: Admin; slim?: boolean }) {
  const { s } = a
  return (
    <Sec t="Clock" aside={<Fx t="Simulated student" />}>
      <div className="row between">
        <div className="col" style={{ ['--g' as string]: '2px' }}>
          <span className="h3 num">Day +{s.day}</span>
          <span className="c num">Streak {s.streak} · {a.due.length} due in the deck · {s.packs} {s.packs === 1 ? 'pack' : 'packs'} opened</span>
        </div>
        <div className="row" style={{ ['--g' as string]: '6px' }}>
          {[1, 3, 7, 30].map((d) => (
            <button key={d} className="btn sec sm num" onClick={() => a.advance(d)}>
              +{d}
            </button>
          ))}
        </div>
      </div>
      <p className="c">Studies 5 days in 7, clears 4 reviews a study day, opens a pack a week. Proven cards on thin evidence fade after 21 days.</p>
      {!slim && (
        <div className="ad-deck">
          <span className="k">Deck due now</span>
          {a.due.length ? (
            <ul>
              {a.due.slice(0, 6).map((d) => (
                <li key={d.id} className="s">
                  {d.t} <span className="c">{d.card}</span>
                </li>
              ))}
              {a.due.length > 6 && <li className="c">and {a.due.length - 6} more</li>}
            </ul>
          ) : (
            <p className="c">Nothing due.</p>
          )}
        </div>
      )}
      <div className="ad-log">
        <span className="k">Event log</span>
        {s.log.length ? (
          <ol>
            {s.log.map((l) => (
              <li key={l.id}>
                <span className="s num"><b>{l.t}</b> → day +{l.day}</span>
                <ul>
                  {l.lines.map((x, i) => (
                    <li key={i} className="c">{x}</li>
                  ))}
                </ul>
              </li>
            ))}
          </ol>
        ) : (
          <p className="c">Move the clock to see what the student’s week does to the deck, packs and plan.</p>
        )}
      </div>
      {s.day > 0 && (
        <button className="btn txt sm" style={{ alignSelf: 'flex-start' }} onClick={a.resetClock}>Back to day 0</button>
      )}
    </Sec>
  )
}

/* ── the student's change log, with undo ── */
export function Sent({ a }: { a: Admin }) {
  const live = a.s.sent
  return (
    <Sec t="Sent to the student" aside={<span className="c">Live presets change the sample record. Undo takes a card back.</span>}>
      {live.length ? (
        <ul className="ad-sent">
          {live.map((c) => (
            <li key={c.id} data-undone={c.undone ? '' : undefined}>
              <div className="grow">
                <p className="s"><b>{c.title}</b></p>
                <p className="c">Day +{c.day} · {c.source} · {c.state === 'applied' ? 'applied' : 'asks first'}{c.undone ? ' · undone' : ''}</p>
              </div>
              {!c.undone && <button className="btn sec sm" onClick={() => a.undo(c.id)}>Undo</button>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="c">Nothing sent yet.</p>
      )}
    </Sec>
  )
}

/* ── the bank and coverage by route (R-026, R-027, R-039) ── */
const STATE_WORD = { r3: 'At R3', low: 'Low coverage', unprovable: 'Rows, none servable', missing: 'Missing data' } as const
export function Bank({ a }: { a: Admin }) {
  const [trust, setTrust] = useState<Trust | 'all'>('all')
  const [fig, setFig] = useState(false)
  const rows = filterBank(BANK, trust, fig)
  return (
    <Sec t="Bank coverage by goal route" aside={<Fx t="Sample bank rows" />}>
      <div className="ad-routes">
        {a.routes.map((rt) => (
          <div key={rt.id} className="ad-route" data-missing={rt.state === 'missing' ? '' : undefined}>
            <div className="row between">
              <span className="h3">{rt.t}</span>
              <span className="c num">{rt.state === 'missing' && !rt.of ? 'No data' : `${rt.r3} of ${rt.of} units at R3`}</span>
            </div>
            {rt.noSample ? (
              <p className="c">{rt.noSample}. This is missing data, not low coverage.</p>
            ) : (
              <ul>
                {rt.rows.map((u) => (
                  <li key={u.id} data-state={u.state}>
                    <span className="s grow">{u.t} <span className="c">{u.weight}</span></span>
                    <span className="ad-pips" aria-label={`${u.n} servable of ${u.items}`}>
                      {Array.from({ length: Math.max(3, u.items) }, (_, i) => (
                        <i key={i} data-k={i < u.n ? 'serve' : i < u.items ? 'row' : 'gap'} />
                      ))}
                    </span>
                    <span className="c ad-ustate">{STATE_WORD[u.state]}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
      <p className="c">Filled pip: servable (machine-checked or better, figure present if needed). Hollow: a row that can’t prove yet. Dashed: no row. R3 is 3 servable.</p>
      <div className="row wrap">
        <div className="ad-seg small" role="tablist">
          {(['all', ...TRUSTS] as const).map((t) => (
            <button key={t} role="tab" aria-selected={trust === t} onClick={() => setTrust(t)}>{t}</button>
          ))}
        </div>
        <label className="ad-inline"><input type="checkbox" checked={fig} onChange={(e) => setFig(e.target.checked)} /> Needs a figure</label>
      </div>
      <table className="ad-table">
        <thead>
          <tr><th>Unit</th><th>Question</th><th>Trust</th><th>Served</th></tr>
        </thead>
        <tbody>
          {rows.map((i) => (
            <tr key={i.id}>
              <td className="c">{i.unit}</td>
              <td className="s">{i.stem}</td>
              <td className="c">{i.trust}</td>
              <td className="c">{i.trust === 'proposed' ? 'No: not checked yet' : i.needsFigure && !i.figure ? 'No: figure missing' : 'Yes'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Sec>
  )
}

/* ── the proof rule beside its shadow (R-025, R-246) ── */
export function Proof({ a }: { a: Admin }) {
  return (
    <Sec t="Proof rule and its shadow" aside={<span className="c">Edit a score above and watch both rules</span>}>
      <table className="ad-table">
        <thead>
          <tr><th>Card</th><th>Tally</th><th>Fast-K (ships)</th><th>Cautious bound (shadow)</th><th>90% lower bound</th></tr>
        </thead>
        <tbody>
          {a.rules.map((r) => (
            <tr key={r.id} data-disagree={r.agree ? undefined : ''}>
              <td className="s">{r.t}</td>
              <td className="c num">{r.tally.right} of {r.tally.total}{r.tally.hinted ? ', hinted' : ''}</td>
              <td className="c">{r.fastK ? 'Proven' : 'Not yet'}</td>
              <td className="c">{r.cautious ? 'Proven' : 'Not yet'}</td>
              <td>
                <span className="ad-lb">
                  <i style={{ left: `${r.low * 100}%` }} />
                  <b style={{ left: '60%' }} />
                </span>
                <span className="c num">{r.low.toFixed(2)}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="c">Rows where the two disagree are marked. The shadow is logged, never shown to students.</p>
    </Sec>
  )
}

/* ── levers (R-050) ── */
export function Levers({ a }: { a: Admin }) {
  const all = a.levers.flatMap((l) => l.results)
  const ok = all.filter((x) => x.pass).length
  return (
    <Sec t="Lever suite" aside={<span className="c num">{ok} of {all.length} hold · run live on the snapshot</span>}>
      <table className="ad-table">
        <thead>
          <tr><th>Lever</th><th>Relation</th>{a.levers[0]?.results.map((r) => <th key={r.persona}>{STUDENTS.find((x) => x.id === r.persona)?.name}</th>)}</tr>
        </thead>
        <tbody>
          {a.levers.map((l) => (
            <tr key={l.id}>
              <td className="s">{PRESETS.find((p) => p.id === l.id)?.t}</td>
              <td className="c">{l.relation}</td>
              {l.results.map((r) => (
                <td key={r.persona}><span className={cx('ad-st', r.pass ? 'pass' : 'fail')}>{r.pass ? 'Holds' : 'Breaks'}</span></td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </Sec>
  )
}

/* ── eval lab (EVL-01 to EVL-06) ── */
function RunChart({ runs, bar, next, better }: { runs: number[]; bar: number; next: number; better: 'up' | 'down' }) {
  const vals = [...runs, bar, next]
  const lo = Math.min(...vals)
  const hi = Math.max(...vals)
  const y = (v: number) => 36 - ((v - lo) / (hi - lo || 1)) * 30
  const w = 120
  const x = (i: number) => 6 + (i * (w - 12)) / Math.max(1, runs.length - 1)
  return (
    <svg width={w} height={42} className="ad-run" aria-hidden>
      <line x1={0} x2={w} y1={y(bar)} y2={y(bar)} className="bar" />
      {next !== bar && <line x1={0} x2={w} y1={y(next)} y2={y(next)} className="next" />}
      <polyline points={runs.map((v, i) => `${x(i)},${y(v)}`).join(' ')} />
      {runs.map((v, i) => (
        <circle key={i} cx={x(i)} cy={y(v)} r={3} data-pass={(better === 'up' ? v >= bar : v <= bar) ? '' : undefined} />
      ))}
    </svg>
  )
}
export function Evals({ a }: { a: Admin }) {
  const grid = useMemo(sampleGrid, [])
  const [call, setCall] = useState<CallId>('narration')
  const budget = a.s.budgets[call] ?? CALLS.find((c) => c.id === call)!.budgetMs
  const win = winner(grid, call, budget)
  const [draft, setDraft] = useState<Record<string, string>>({})
  const lever = a.levers.flatMap((l) => l.results)
  return (
    <>
      <Sec t="Bars, with the ratchet" aside={<Fx t="Sample runs" />}>
        <p className="c">A bar rises one step after two passing runs and never moves back. Add a run to see it move.</p>
        <table className="ad-table">
          <thead><tr><th>Eval</th><th>Runs</th><th>Bar</th><th>Next bar</th><th>Add a run</th></tr></thead>
          <tbody>
            <tr>
              <td className="s">Lever relations hold</td>
              <td className="c num">Live: {lever.filter((x) => x.pass).length} of {lever.length}</td>
              <td className="c num">100%</td><td className="c">—</td><td />
            </tr>
            {SUITES.map((su) => {
              const runs = [...su.runs, ...(a.s.runs[su.id] ?? [])]
              const now = { ...su, runs }
              const next = ratchet(now)
              return (
                <tr key={su.id}>
                  <td className="s">{su.t}</td>
                  <td><RunChart runs={runs} bar={su.bar} next={next} better={su.better} /></td>
                  <td className="c num">{su.bar}{su.unit === '%' ? '%' : su.unit === 'ms' ? ' ms' : ''} <span className="faint">({su.better === 'up' ? 'or more' : 'or less'})</span></td>
                  <td className="c num">{next !== su.bar ? `${next} (raised)` : 'Held'}</td>
                  <td>
                    <form className="row" style={{ ['--g' as string]: '4px' }} onSubmit={(e) => {
                      e.preventDefault()
                      const v = Number(draft[su.id])
                      if (!Number.isFinite(v) || draft[su.id] === '') return
                      a.set((x) => ({ runs: { ...x.runs, [su.id]: [...(x.runs[su.id] ?? []), v] } }))
                      setDraft((d) => ({ ...d, [su.id]: '' }))
                    }}>
                      <input className="num" aria-label={`New run for ${su.t}`} value={draft[su.id] ?? ''} onChange={(e) => setDraft((d) => ({ ...d, [su.id]: e.target.value }))} placeholder={String(su.runs.at(-1))} />
                      <button className="btn sec sm">Add</button>
                      {runs.length > su.runs.length && <span className={cx('ad-st', passes(su, runs.at(-1)!) ? 'pass' : 'fail')}>{passes(su, runs.at(-1)!) ? 'Pass' : 'Fail'}</span>}
                    </form>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </Sec>
      <Sec t="Model grid" aside={<Fx t="Sample cells" />}>
        <div className="row wrap">
          <div className="ad-seg small" role="tablist">
            {CALLS.map((c) => (
              <button key={c.id} role="tab" aria-selected={call === c.id} onClick={() => setCall(c.id)}>{c.t}</button>
            ))}
          </div>
          <label className="ad-inline">
            Latency budget <input type="number" step={250} min={250} value={budget} onChange={(e) => a.set((x) => ({ budgets: { ...x.budgets, [call]: Number(e.target.value) || 250 } }))} /> ms
          </label>
        </div>
        <table className="ad-grid">
          <thead><tr><th />{EFFORTS.map((e) => <th key={e} className="c">{e}</th>)}</tr></thead>
          <tbody>
            {MODELS.map((m) => (
              <tr key={m}>
                <th className="s">{m}</th>
                {EFFORTS.map((e) => {
                  const c = grid.find((g) => g.call === call && g.model === m && g.effort === e)!
                  const over = c.ms > budget
                  const isWin = win && win.model === m && win.effort === e
                  return (
                    <td key={e} data-over={over ? '' : undefined} data-win={isWin ? '' : undefined} style={{ ['--q' as string]: c.quality }}>
                      <b className="num">{c.quality.toFixed(2)}</b>
                      <span className="c num">{c.ms} ms · {c.paise} p</span>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="c">{win ? `Default: ${win.model}, ${win.effort} effort. The cheapest cell within 0.02 of the best one inside the budget.` : 'No cell fits this budget. Raise it.'}</p>
      </Sec>
      <Sec t="Held-out and baselines" aside={<Fx t="Sample numbers" />}>
        <p className="c num">{HELD_OUT.students} held-out students · {HELD_OUT.hash} · {HELD_OUT.lastRun}. Aggregates only.</p>
        <table className="ad-table">
          <thead><tr><th>Suite</th><th>Ours</th><th>Plain model</th><th>No model</th></tr></thead>
          <tbody>
            {BASELINES.map((b) => (
              <tr key={b.suite}>
                <td className="s">{b.suite}</td>
                <td className="c num">{b.suite.startsWith('Lever') ? `${Math.round((lever.filter((x) => x.pass).length / Math.max(1, lever.length)) * 100)}% (live)` : b.ours}</td>
                <td className="c num">{b.plain}</td>
                <td className="c num">{b.none}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="c">{ORACLE_LINE}</p>
      </Sec>
      <Sec t="Review queue" aside={<span className="c num">{a.s.cases} cases in the suite</span>}>
        <ul className="ad-queue">
          {QUEUE_SEED.map((q) => {
            const st = a.s.queue[q.id] ?? 'review'
            return (
              <li key={q.id} data-st={st}>
                <div className="grow">
                  <p className="s"><span className="k">{q.kind}</span> {q.made}</p>
                  <p className="c">{q.failed}</p>
                </div>
                {st === 'review' ? (
                  <div className="row" style={{ ['--g' as string]: '6px' }}>
                    <button className="btn sec sm" onClick={() => a.decide(q.id, 'added')}>Add as a case</button>
                    <button className="btn txt sm" onClick={() => a.decide(q.id, 'dismissed')}>Not a failure</button>
                  </div>
                ) : (
                  <span className="c">{st === 'added' ? 'Added' : 'Dismissed'}</span>
                )}
              </li>
            )
          })}
        </ul>
      </Sec>
    </>
  )
}
