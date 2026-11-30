/**
 * Plan on /mvp, the parts PRD v2 adds (rules in planRules.ts):
 *   CupLetter    R-207: the line typed at goal start, shown at the cup. Written here if it's empty.
 *   TrailPast    TRL-08 the skip list, TRL-04 the peek past the cup, TRL-05 the 404 with the next goal.
 *   ExamPaper    EXM-03: what this paper asks, by count, with the student's proof word, and "Mock this paper".
 *   Runway       OUT-14: the SPI needed each term, or "not reachable".
 *   GoalsView    R-340 to R-343: interest and evidence side by side, the fit band, the override; 03g §4 the deep-goal maps.
 */
import { useState, type CSSProperties } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { ProtoPicker, useVariant, worstCase } from './ProtoPicker'
import {
  addBack,
  addedBack,
  BAND_WORD,
  DEEP,
  evidencePoints,
  fitBand,
  GOALS,
  NEXT_GOAL,
  overrideLine,
  paperAsks,
  PAPERS,
  PEEK,
  runway,
  runwayInput,
  skipList,
  skipWhy,
  TERMS_LEFT,
  trailNotes,
  type GoalRead
} from './planRules'
import './plan-more.css'

/* ---------- R-207: the letter, at the cup ---------- */

export function CupLetter() {
  useTrack(trailNotes)
  const [edit, setEdit] = useState(false)
  const [draft, setDraft] = useState(trailNotes.letter)
  if (edit || !trailNotes.letter) {
    return (
      <form
        className="p-letter-form"
        onSubmit={(e) => {
          e.preventDefault()
          trailNotes.letter = draft.trim()
          setEdit(false)
        }}
      >
        <label htmlFor="p-letter">One line to future you, for when the cup is full</label>
        <span>
          <input id="p-letter" value={draft} maxLength={140} onChange={(e) => setDraft(e.target.value)} placeholder="Future me: …" />
          <button className="pill small accent" disabled={!draft.trim()}>
            Keep it
          </button>
        </span>
      </form>
    )
  }
  return (
    <blockquote className="p-letter">
      <p>{trailNotes.letter}</p>
      <footer>
        You wrote this when you started.{' '}
        <button type="button" className="b-quiet" onClick={() => (setDraft(trailNotes.letter), setEdit(true))}>
          Change it
        </button>
      </footer>
    </blockquote>
  )
}

/* ---------- TRL-08, TRL-04, TRL-05: past the cup ---------- */

export function TrailPast() {
  useTrack(trailNotes, journey)
  const skips = skipList()
  const back = addedBack()
  const peek = PEEK[journey.personaId]
  return (
    <div className="p-past">
      {(skips.length > 0 || back.length > 0) && (
        <section className="p-skip" aria-labelledby="p-skip-h" data-req="TRL-08 R-225">
          <h3 id="p-skip-h">Left out on purpose</h3>
          <p className="p-skip-sub">Your goal doesn’t need these. Course topics are never cut, only made lighter.</p>
          <ul>
            {skips.map((x) => (
              <li key={x.id}>
                <span>
                  <b>{x.t}</b>
                  <small>{skipWhy(x)}</small>
                </span>
                <button type="button" className="pill small" onClick={() => addBack(x.id)}>
                  <Icon name="plus" size={14} /> Add it back
                </button>
              </li>
            ))}
            {back.map((x) => (
              <li key={x.id} className="is-back">
                <span>
                  <b>{x.t}</b>
                  <small>Back on your trail, in the first stretch.</small>
                </span>
                <Icon name="check" size={16} />
              </li>
            ))}
          </ul>
        </section>
      )}
      {/* TRL-04: past the cup the page resists, then a faded season 2, labelled so it never reads as a plan */}
      <section className="p-peek" aria-labelledby="p-peek-h" data-req="TRL-04">
        <h3 id="p-peek-h">A peek, not a plan</h3>
        <ol>
          {peek.map((t, i) => (
            <li key={t} style={{ '--i': i } as CSSProperties}>
              <i aria-hidden="true" />
              {t}
            </li>
          ))}
        </ol>
      </section>
      <section className="p-404" data-req="TRL-05">
        <b aria-hidden="true">404</b>
        <p>You’re on your own from here.</p>
        <p className="p-404-next">
          Not really. When this goal is done, the next one could be <a href="#fork">{NEXT_GOAL[journey.personaId]}</a>.
        </p>
      </section>
    </div>
  )
}

/* ---------- EXM-03: what this paper asks ---------- */

const EXAM_VARIANTS = ['Bars', 'Ladder'] as const
export function ExamPaper() {
  useTrack(journey)
  const [variant, setVariant] = useVariant(EXAM_VARIANTS, 'exam')
  const [id, setId] = useState(PAPERS[0]!.id)
  const p = PAPERS.find((x) => x.id === id)!
  const asks = paperAsks(p)
  const rows = worstCase()
    ? [...asks.rows, { t: 'Inter-process communication with shared memory, pipes and message queues', n: 2, line: 'in 2 of 4 papers', proof: null, word: 'Not started', years: [2023, 2025] }]
    : asks.rows
  const top = Math.max(1, ...p.topics.map((t) => t.n))
  return (
    <div className={cx('p-exam', `v-${variant.toLowerCase()}`)} data-req="EXM-03 R-199">
      <nav className="p-exam-pick" aria-label="Which paper">
        {PAPERS.map((x) => (
          <button key={x.id} type="button" className={cx('pill small', { accent: x.id === id })} aria-pressed={x.id === id} onClick={() => setId(x.id)}>
            {x.short} {x.kind}
          </button>
        ))}
      </nav>
      {asks.gated ? (
        <div className="p-exam-empty">
          <Icon name="checked-doc" size={28} />
          <p>We have too few dated {p.short} papers to count topics yet. Counts show from three.</p>
          <a className="pill small" href="#arena">
            Practise in the Arena
          </a>
        </div>
      ) : (
        <>
          <ol className="p-asks">
            {rows.map((r, i) => (
              <li key={r.t} style={{ '--i': i, '--w': r.n / top } as CSSProperties}>
                <span className="p-ask-t">
                  <b>{r.t}</b>
                  <small title={`Asked in ${r.years.join(', ')}`}>
                    {r.line}
                    <span className="p-years"> · {r.years.join(', ')}</span>
                  </small>
                </span>
                <span className="p-ask-bar" aria-hidden="true">
                  <i />
                </span>
                <span className={cx('p-you', r.proof ?? 'new')}>You: {r.word}</span>
              </li>
            ))}
          </ol>
          {asks.once > 0 && <p className="p-exam-note">{asks.once === 1 ? 'One more topic was asked once.' : `${asks.once} more topics were asked once.`} We only count a topic asked twice.</p>}
          <div className="p-exam-go">
            <a className="pill go accent" href={`#arena/mock/${p.id}`}>
              Mock this paper <Icon name="arrow" size={16} />
            </a>
            <small>
              {p.mins} minutes, in its format, past-paper questions first. Counts are what was asked, never what will be.
            </small>
          </div>
        </>
      )}
      <ProtoPicker label="Exam" names={EXAM_VARIANTS} value={variant} onChange={setVariant} />
    </div>
  )
}

/* ---------- OUT-14: the CPI runway ---------- */

export function Runway() {
  useTrack(runwayInput)
  const { cpi, done, target } = runwayInput
  const r = runway(cpi, done, target, TERMS_LEFT)
  const left = TERMS_LEFT.reduce((a, t) => a + t.credits, 0)
  const best = Math.floor(((cpi * done + 10 * left) / (done + left)) * 100) / 100
  const num = (k: 'cpi' | 'done' | 'target', min: number, max: number) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const v = Number(e.target.value)
    if (Number.isFinite(v)) runwayInput[k] = Math.min(max, Math.max(min, v))
  }
  return (
    <section className="p-runway" aria-labelledby="p-run-h" data-req="OUT-14 R-142">
      <header>
        <h2 id="p-run-h">
          <Icon name="calculator" size={18} /> CPI runway
        </h2>
        <div className="p-run-in">
          <label>
            CPI now <input type="number" inputMode="decimal" min={0} max={10} step={0.01} value={cpi} onChange={num('cpi', 0, 10)} />
          </label>
          <label>
            Credits done <input type="number" inputMode="numeric" min={0} max={300} step={1} value={done} onChange={num('done', 0, 300)} />
          </label>
          <label>
            Target <input type="number" inputMode="decimal" min={0} max={10} step={0.1} value={target} onChange={num('target', 0, 10)} />
          </label>
        </div>
      </header>
      {r.need == null ? (
        <p className="p-run-say is-no">
          Not reachable. Even 10 in every term ends at {best.toFixed(2)}. A target of {Math.floor(best * 10) / 10} is.
        </p>
      ) : (
        <>
          <p className="p-run-say">
            {r.already ? `You’re there. ${r.need.toFixed(2)} a term keeps it.` : `${r.need.toFixed(2)} SPI a term gets you to ${target}.`}
          </p>
          <ol className="p-run-bars">
            {r.terms.map((t, i) => (
              <li key={t.n} style={{ '--h': (t.need ?? 0) / 10, '--i': i } as CSSProperties}>
                <span className="p-run-bar">
                  <b>{t.need?.toFixed(1)}</b>
                </span>
                <small>{t.n}</small>
                <small className="p-run-cr">{t.credits} credits</small>
              </li>
            ))}
          </ol>
        </>
      )}
      <p className="p-run-foot">Worked out by code from your numbers. The same in every term, the gentlest path.</p>
    </section>
  )
}

/* ---------- R-340 to R-343, IVE-01, 03g §4: goals ---------- */

const INTEREST_STEP = { Curious: 1, Keen: 2, Committed: 3 } as const

function GoalRow({ g, i }: { g: GoalRead; i: number }) {
  const band = fitBand(g.coverage, g.outside)
  const over = i === 0 ? overrideLine(g) : null
  return (
    <li className="p-goal" style={{ '--i': i } as CSSProperties}>
      <h3>
        {g.t}
        {i === 0 && <small>You lead with this</small>}
      </h3>
      <div className="p-two">
        <div className="p-side">
          <span className="p-side-k">Interest</span>
          <span className="p-steps" aria-label={`${g.interest}, ${INTEREST_STEP[g.interest]} of 3`}>
            {[1, 2, 3].map((n) => (
              <i key={n} data-on={n <= INTEREST_STEP[g.interest] || undefined} />
            ))}
          </span>
          <b>{g.interest}</b>
          <small>{g.interestWhy}</small>
        </div>
        <div className="p-side">
          <span className="p-side-k">Evidence</span>
          <span className="p-meter" aria-hidden="true">
            <i style={{ '--w': g.of ? g.proven / g.of : 0 } as CSSProperties} />
          </span>
          <b>
            {g.proven} of {g.of} cards proven
          </b>
          <small>
            {BAND_WORD[band]}
            {g.coverage != null && ` (${Math.round(g.coverage * 100)}%)`}
          </small>
        </div>
      </div>
      {over && <p className="p-over">{over} Your call.</p>}
    </li>
  )
}

const GOAL_VARIANTS = ['Side by side', 'Stacked'] as const
export function GoalsView() {
  const [variant, setVariant] = useVariant(GOAL_VARIANTS, 'goals')
  const [deep, setDeep] = useState<string | null>(null)
  const [asked, setAsked] = useState<string | null>(null)
  const goals = worstCase() ? [{ ...GOALS[3]!, t: 'Computational biology and bioinformatics research' }, ...GOALS.slice(0, 3)] : GOALS
  const points = evidencePoints(goals)
  const map = DEEP.find((g) => g.id === deep) ?? null
  return (
    <div className={cx('p-goals', `v-${variant === 'Stacked' ? 'stacked' : 'side'}`)} data-req="R-340 R-342 R-343 IVE-01 R-022">
      {points && (
        <div className="p-ask" role="status">
          {asked ? (
            <p>Fine. I’ll start with {asked}. Nothing else moves.</p>
          ) : (
            <>
              <p>
                Your checks point to {points.t}. Which do you want to test first?
              </p>
              <span>
                <button type="button" className="pill small accent" onClick={() => setAsked(points.t)}>
                  {points.t}
                </button>
                <button type="button" className="pill small" onClick={() => setAsked(goals[0]!.t)}>
                  {goals[0]!.t}
                </button>
              </span>
            </>
          )}
        </div>
      )}
      <ol className="p-goal-list">
        {goals.map((g, i) => (
          <GoalRow key={g.id + i} g={g} i={i} />
        ))}
      </ol>
      <p className="p-goals-rule">Interest and evidence stay apart. There’s no single fit score, and the goal is always yours to keep.</p>

      <section className="p-deep" aria-labelledby="p-deep-h" data-req="03g-4 KG-04">
        <h2 id="p-deep-h">
          <Icon name="route" size={18} /> Other goals, mapped
        </h2>
        <nav className="p-deep-pick" aria-label="Goal maps">
          {DEEP.map((g) => (
            <button key={g.id} type="button" className={cx('pill small', { accent: g.id === deep })} aria-pressed={g.id === deep} onClick={() => setDeep(g.id === deep ? null : g.id)}>
              {g.t}
            </button>
          ))}
        </nav>
        {map ? (
          <div key={map.id} className="p-map">
            <p className="p-map-aim">{map.aim}</p>
            <ol>
              {map.stretches.map((s) => (
                <li key={s.t}>
                  <h4>{s.t}</h4>
                  <ul>
                    {s.stops.map((x) => (
                      <li key={x.id}>
                        <i aria-hidden="true" />
                        <b>{x.t}</b>
                        <small>{x.how}</small>
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
              <li className="p-map-mock">
                <h4>Goal mock</h4>
                <p>{map.mock}</p>
              </li>
            </ol>
            {map.note && <p className="p-map-note">{map.note}</p>}
          </div>
        ) : (
          <p className="p-deep-empty">Pick one to see its stops and how each is proven.</p>
        )}
      </section>
      <ProtoPicker label="Goals" names={GOAL_VARIANTS} value={variant} onChange={setVariant} />
    </div>
  )
}
