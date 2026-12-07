/**
 * Admin's judge-facing parts (PRD v2 `04` §4.8, `07` §7.2): judge presets with a before and after plan diff (R-053),
 * the lever suite run live (R-050), the admin clock (R-036), the question bank (R-026, R-039, R-027), the proof rule
 * and its shadow (R-025, R-246), and the eval lab (EVL-01 to EVL-06). Plain tables on purpose: hierarchy, not the
 * Board look. Rules in `adminLab.ts` and `evalLab.ts`.
 */
import { useState } from 'react'
import { GlassCheckbox, GlassTabs } from '@/base/glass'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { NAMES, PERSONAS, journey, persona, setProof, type PersonaId } from '@/base/journey'
import { useTrack } from '@/base/store'
import { PRESETS, TRUSTS, coverage, filterBank, leverSuite, proofRules, runPreset, servable, simulate, type DiffKind, type PlanSnap, type PresetResult, type Trust } from './adminLab'
import { BANK, BASELINES, CALLS, EFFORTS, HELD_OUT, MODELS, ORACLE_LINE, SUITES, decide, lab, passes, ratchet, sampleGrid, winner, type CallId } from './evalLab'
import { add, dayLabel, log } from './log'
import './admin-lab.css'
import { EmptyState } from '@/base/motion/EmptyState'

const other = (id: PersonaId): PersonaId => (id === 'sde' ? 'pm' : 'sde')
const KIND_WORD: Record<DiffKind, string> = { proven: 'Proven', slipped: 'Slipped', added: 'Added', removed: 'Removed', earlier: 'Earlier', stashed: 'Stashed', course: 'Course', support: 'Support' }

function Summary({ s, label }: { s: PlanSnap | null; label: string }) {
  return (
    <div className="adm-snap">
      <small>{label}</small>
      {s ? (
        <>
          <b>Version {s.version}</b>
          <span>
            {s.readiness}% ready · {Number.isFinite(s.weeks) ? `${s.weeks} weeks` : 'never'} at {s.hours} h a week
          </span>
          <span>{s.cards.length} cards{s.stashed.length ? `, ${s.stashed.length} stashed` : ''}{s.band ? ` · ${s.band}` : ''}</span>
        </>
      ) : (
        <b>No student yet</b>
      )}
    </div>
  )
}

/* ── R-053, R-050 ─────────────────────────────────────── */

export function JudgePresets() {
  useTrack(journey, log)
  const [r, setR] = useState<PresetResult | null>(null)
  const [sent, setSent] = useState(false)
  const [suite, setSuite] = useState<ReturnType<typeof leverSuite> | null>(null)
  const who = journey.personaId
  const run = (id: (typeof PRESETS)[number]['id']) => (setR(runPreset(id, persona(), PERSONAS[other(who)])), setSent(false))
  function send() {
    if (!r) return
    if (r.id === 'up' || r.id === 'down') for (const row of r.rows) if (row.kind === 'proven' || row.kind === 'slipped') {
      const c = r.after.cards.find((x) => x.t === row.t)
      if (c) setProof(c.id, c.proof, r.id === 'up' ? '4 of 4 on a quiz (admin edit)' : '1 of 4 on a quiz (admin edit)')
    }
    add({ tier: r.card.tier, title: r.card.title, why: r.card.why, source: `Admin preset: ${r.edit}`, state: r.card.state })
    setSent(true)
  }
  return (
    <>
      <section data-req="R-053">
        <h2>Judge presets</h2>
        {/* GAP: sample. POST /api/admin/lab/presets/{preset} and /lever-suite exist on the backend and are not wired yet. */}
        <p className="adm-sample" role="note">Sample: runs on the two sample personas in this browser. The backend’s preset route isn’t wired here yet.</p>
        <p className="muted">One click runs what a judge would try on {NAMES[who]}, and shows the plan before and after with the reasons. Nothing changes for the student until you send the change card.</p>
        <div className="mv-row">
          {PRESETS.map((p) => (
            <button key={p.id} type="button" className={cx('pill small', { accent: r?.id === p.id })} onClick={() => run(p.id)}>
              {p.t} <small className="adm-jdg">{p.jdg}</small>
            </button>
          ))}
        </div>
        {!r ? (
          <EmptyState scene="list" title="Pick a preset">The diff, the reasons and the change card the student would get show here.</EmptyState>
        ) : (
          <div className="adm-diff" role="region" aria-label="Before and after">
            <p className="adm-edit">
              <Icon name="pen" size={14} /> {r.edit}
            </p>
            <div className="adm-snaps">
              <Summary s={r.before} label="Before" />
              <Icon name="arrow" size={18} />
              <Summary s={r.after} label="After" />
            </div>
            {r.after.infeasible && (
              <div className="adm-warn" role="status">
                <b>Can’t fit as asked.</b> {r.after.infeasible} Options: {r.after.options!.join(' · ')}.
              </div>
            )}
            <table className="mv-table plain">
              <thead>
                <tr>
                  <th>Change</th>
                  <th>Card</th>
                  <th>What moved</th>
                </tr>
              </thead>
              <tbody>
                {r.rows.length === 0 ? (
                  <tr>
                    <td colSpan={3}>No card moved.</td>
                  </tr>
                ) : (
                  r.rows.slice(0, 14).map((x, i) => (
                    <tr key={i}>
                      <td>
                        <span className={cx('adm-kind', `is-${x.kind}`)}>{KIND_WORD[x.kind]}</span>
                      </td>
                      <td>{x.t}</td>
                      <td>{x.line}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
            {r.rows.length > 14 && <small className="muted">and {r.rows.length - 14} more</small>}
            <ul className="adm-reasons">
              {r.reasons.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
            <div className="adm-card">
              <span>
                <small>Change card the student gets · tier {r.card.tier} · {r.card.state}</small>
                <b>{r.card.title}</b>
                {r.card.why}
              </span>
              <button type="button" className="pill small accent" disabled={sent} onClick={send}>
                {sent ? `Sent to ${NAMES[who]}` : 'Send the change card'}
              </button>
            </div>
          </div>
        )}
      </section>

      <section data-req="R-050">
        <h2>Lever suite</h2>
        <p className="muted">Each preset is also a relation code checks on every sample student: the direction the plan must move.</p>
        <div className="mv-row">
          <button type="button" className="pill small" onClick={() => setSuite(leverSuite(PERSONAS))}>
            <Icon name="bolt" size={14} /> {suite ? 'Run again' : 'Run the suite'}
          </button>
          {suite && (
            <span className="adm-score" role="status">
              {suite.flatMap((x) => x.results).filter((x) => x.pass).length} of {suite.flatMap((x) => x.results).length} pass
            </span>
          )}
        </div>
        {suite && (
          <table className="mv-table plain">
            <thead>
              <tr>
                <th>Lever</th>
                <th>Relation</th>
                {(Object.keys(PERSONAS) as PersonaId[]).map((id) => (
                  <th key={id}>{NAMES[id]}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {suite.map((row) => (
                <tr key={row.id}>
                  <td>{PRESETS.find((p) => p.id === row.id)!.t}</td>
                  <td>{row.relation}</td>
                  {row.results.map((x) => (
                    <td key={x.persona}>
                      <span className={cx('adm-pass', { no: !x.pass })}>{x.pass ? 'Pass' : 'Fail'}</span>
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  )
}

/* ── R-036 ──────────────────────────────────────────────── */

export function AdminClock() {
  useTrack(journey, log)
  const [lines, setLines] = useState<string[]>([])
  function go(days: number) {
    const proven = persona().branches.flatMap((b) => b.skills).filter((s) => s.proof === 'proven')
    const sim = simulate(log.today, days, journey.streak, proven)
    log.today += days
    journey.streak = sim.streak
    for (const id of sim.fading) setProof(id, 'fading', 'Proven, then no review in 21 days')
    if (sim.fading.length) add({ tier: 1, title: `${sim.fading.length === 1 ? 'A card is' : `${sim.fading.length} cards are`} fading`, why: 'No review in three weeks, on thin evidence. They’re back in the Daily Deck first.', source: 'Admin clock', state: 'applied' })
    setLines([`Moved ${days} ${days === 1 ? 'day' : 'days'} to ${dayLabel(log.today)}.`, ...sim.lines])
  }
  return (
    <div className="adm-clock" data-req="R-036">
      <div className="mv-row">
        {[1, 3, 7, 30].map((d) => (
          <button key={d} type="button" className="pill small" onClick={() => go(d)}>
            +{d} {d === 1 ? 'day' : 'days'}
          </button>
        ))}
      </div>
      {lines.length > 0 && (
        <ol className="adm-log" role="status" aria-label="What the simulated student did">
          {lines.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ol>
      )}
    </div>
  )
}

/* ── R-026, R-039, R-027 ────────────────────────────────── */

export function QuestionBank() {
  const [trust, setTrust] = useState<Trust | 'all'>('all')
  const [fig, setFig] = useState(false)
  const rows = filterBank(BANK, trust, fig)
  const units = PERSONAS.sde.branches.flatMap((b) => b.skills).filter((s) => BANK.some((i) => i.unit === s.id))
  const cov = coverage(BANK, units)
  return (
    <>
      <section data-req="R-026 R-039">
        <h2>Question bank (sample)</h2>
        {/* GAP: sample rows. GET /api/admin/lab/bank and /bank/coverage exist and are not wired yet. */}
        <div className="mv-row">
          <GlassTabs
            aria-label="Filter by trust"
            size="sm"
            options={(['all', ...TRUSTS] as const).map((t) => ({
              value: t,
              label: (
                <>
                  {t === 'all' ? 'All' : t} <small className="adm-jdg">{t === 'all' ? BANK.length : BANK.filter((i) => i.trust === t).length}</small>
                </>
              )
            }))}
            value={trust}
            onValueChange={setTrust}
          />
          <span className="adm-check">
            <GlassCheckbox size="sm" label="Needs a figure only" checked={fig} onChange={setFig} />
          </span>
        </div>
        {rows.length === 0 ? (
          <EmptyState scene="search" title="No match">No item matches both filters. Loosen one.</EmptyState>
        ) : (
          <table className="mv-table plain">
            <thead>
              <tr>
                <th>Item</th>
                <th>Unit</th>
                <th>Trust</th>
                <th>Figure</th>
                <th>Served</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((i) => (
                <tr key={i.id}>
                  <td>{i.stem}</td>
                  <td>{i.unit}</td>
                  <td>{i.trust}</td>
                  <td>{i.needsFigure ? (i.figure ? 'Attached' : 'Missing') : '—'}</td>
                  <td>
                    <span className={cx('adm-pass', { no: !servable(i) })}>{servable(i) ? 'Yes' : i.trust === 'proposed' ? 'No, not checked' : 'No, figure missing'}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="muted">Only machine-checked or better can prove a card. An item that needs a figure is never served without it.</p>
      </section>

      <section data-req="R-027">
        <h2>Coverage for {NAMES.sde} (sample)</h2>
        <table className="mv-table plain">
          <thead>
            <tr>
              <th>Unit</th>
              <th>Weight</th>
              <th>Servable questions</th>
              <th>R3 (3 or more)</th>
            </tr>
          </thead>
          <tbody>
            {cov.map((u) => (
              <tr key={u.id}>
                <td>{u.t}</td>
                <td>{u.weight}</td>
                <td>{u.n}</td>
                <td>
                  <span className={cx('adm-pass', { no: !u.r3 })}>{u.r3 ? 'Yes' : u.canProve ? 'Not yet' : 'Can’t prove yet'}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted">
          {cov.filter((u) => u.r3).length} of {cov.length} units at R3. Sample rows; the real bank comes from the pipeline in `04f`.
        </p>
      </section>
    </>
  )
}

/* ── R-025, R-246 ───────────────────────────────────────── */

export function ProofRule() {
  useTrack(journey)
  const rows = proofRules(Object.values(PERSONAS).flatMap((p) => p.branches.flatMap((b) => b.skills)))
  const split = rows.filter((x) => !x.agree).length
  return (
    <section data-req="R-025 R-246">
      <h2>Proof rule (sample)</h2>
      {/* GAP: sample cards. GET /api/admin/lab/proof-rule exists and is not wired yet; the live rule is on Backend above. */}
      <p className="muted">
        <b>In use:</b> the fast-K bar (3 right, at 75% or better, the last one without a hint), with Elo for item difficulty once the bank is calibrated. <b>Shadow:</b> prototype 2’s cautious bound (90% lower bound above 0.6) runs on the same answers and is only logged. The switch waits on the e12 run: false Proven at 5% or under.
      </p>
      <table className="mv-table plain">
        <thead>
          <tr>
            <th>Card</th>
            <th>Answers</th>
            <th>Fast-K (ships)</th>
            <th>Cautious bound (shadow)</th>
            <th>Lower bound</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((x) => (
            <tr key={x.id} className={cx({ on: !x.agree })}>
              <td>{x.t}</td>
              <td>
                {x.tally.right} of {x.tally.total}
                {x.tally.hinted ? `, ${x.tally.hinted} hinted` : ''}
              </td>
              <td>{x.fastK ? 'Proven' : 'Not yet'}</td>
              <td>{x.cautious ? 'Proven' : 'Not yet'}</td>
              <td>{x.low.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">{split ? `The rules disagree on ${split} ${split === 1 ? 'card' : 'cards'}, highlighted.` : 'Both rules agree on every card.'}</p>
    </section>
  )
}

/* ── EVL-01 to EVL-06 ───────────────────────────────────── */

const grid = sampleGrid()
const fmt = (v: number, unit: string) => (unit === '%' ? `${v}%` : unit === 'ms' ? `${v.toLocaleString('en-IN')} ms` : v.toFixed(2))

export function EvalLab() {
  useTrack(lab)
  const [call, setCall] = useState<CallId>('narration')
  const c = CALLS.find((x) => x.id === call)!
  const w = winner(grid, call, c.budgetMs)
  const levers = leverSuite(PERSONAS).flatMap((x) => x.results)
  const open = lab.queue.filter((q) => q.state === 'review')
  return (
    <>
      <p className="adm-sample" role="note">
        Sample numbers in the runner’s shape, except the lever suite, which runs live. `python -m evals` fills the rest once it’s connected.
      </p>

      <section data-req="EVL-06">
        <h2>Bars</h2>
        <table className="mv-table plain">
          <thead>
            <tr>
              <th>Eval</th>
              <th>Last runs</th>
              <th>Bar</th>
              <th>Now</th>
              <th>Next bar</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Lever relations hold (live)</td>
              <td>{levers.filter((x) => x.pass).length} of {levers.length}</td>
              <td>100%</td>
              <td>
                <span className={cx('adm-pass', { no: levers.some((x) => !x.pass) })}>{levers.every((x) => x.pass) ? 'Pass' : 'Fail'}</span>
              </td>
              <td>100%</td>
            </tr>
            {SUITES.map((s) => {
              const last = s.runs[s.runs.length - 1]!
              const next = ratchet(s)
              return (
                <tr key={s.id}>
                  <td>{s.t}</td>
                  <td>{s.runs.map((v) => fmt(v, s.unit)).join(' → ')}</td>
                  <td>{fmt(s.bar, s.unit)}</td>
                  <td>
                    <span className={cx('adm-pass', { no: !passes(s, last) })}>{passes(s, last) ? 'Pass' : 'Fail'}</span>
                  </td>
                  <td>{next !== s.bar ? `${fmt(next, s.unit)}, raised after two passes` : fmt(s.bar, s.unit)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>

      <section data-req="EVL-04">
        <h2>Model grid</h2>
        <div className="mv-row">
          <GlassTabs aria-label="Call type" size="sm" options={CALLS.map((x) => ({ value: x.id, label: x.t }))} value={call} onValueChange={setCall} />
        </div>
        <table className="mv-table plain adm-grid">
          <thead>
            <tr>
              <th>Model</th>
              {EFFORTS.map((e) => (
                <th key={e}>{e}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {MODELS.map((m) => (
              <tr key={m}>
                <td>{m}</td>
                {EFFORTS.map((e) => {
                  const cell = grid.find((g) => g.call === call && g.model === m && g.effort === e)!
                  const win = w === cell
                  return (
                    <td key={e} className={cx({ win, over: cell.ms > c.budgetMs })}>
                      <b>{cell.quality.toFixed(2)}</b>
                      <small>
                        {(cell.ms / 1000).toFixed(1)} s · ₹{(cell.paise / 100).toFixed(2)}
                      </small>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted">
          {w ? `Default for ${c.t.toLowerCase()}: ${w.model} at ${w.effort}, the cheapest within 0.02 of the best under ${c.budgetMs / 1000} s.` : `No cell fits the ${c.budgetMs / 1000} s budget.`} Greyed cells are over budget.
        </p>
      </section>

      <section data-req="EVL-02 EVL-03 R-052">
        <h2>Held-out and baselines</h2>
        <p className="muted">
          {HELD_OUT.students} held-out students, used only for reporting. The runner prints aggregates, never profiles. Hash {HELD_OUT.hash} (sample) · {HELD_OUT.lastRun}.
        </p>
        <table className="mv-table plain">
          <thead>
            <tr>
              <th>Suite</th>
              <th>Ours</th>
              <th>Plain model</th>
              <th>No model</th>
            </tr>
          </thead>
          <tbody>
            {BASELINES.map((b) => (
              <tr key={b.suite}>
                <td>{b.suite}</td>
                <td>{b.suite.startsWith('Lever') ? `${Math.round((levers.filter((x) => x.pass).length / levers.length) * 100)}%` : b.ours}</td>
                <td>{b.plain}</td>
                <td>{b.none}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted">{ORACLE_LINE}</p>
      </section>

      <section data-req="EVL-01">
        <h2>Review queue</h2>
        <p className="muted">
          The generator makes hard cases; code runs the product on them and judges. Each failure waits here to become a regression case. {lab.cases} cases in the suite.
        </p>
        {open.length === 0 ? (
          <EmptyState scene="clear" title="Nothing to review">New failures land here after the next generator run.</EmptyState>
        ) : (
          <ul className="adm-queue">
            {open.map((q) => (
              <li key={q.id}>
                <span>
                  <small>
                    {q.id} · {q.kind}
                  </small>
                  <b>{q.made}</b>
                  {q.failed}
                </span>
                <button type="button" className="pill small accent" onClick={() => decide(q.id, 'added')}>
                  Add as a case
                </button>
                <button type="button" className="pill small" onClick={() => decide(q.id, 'dismissed')}>
                  Not a failure
                </button>
              </li>
            ))}
          </ul>
        )}
        {lab.queue.some((q) => q.state !== 'review') && (
          <p className="muted" role="status">
            Done: {lab.queue.filter((q) => q.state === 'added').length} added, {lab.queue.filter((q) => q.state === 'dismissed').length} dismissed.
          </p>
        )}
      </section>
    </>
  )
}

