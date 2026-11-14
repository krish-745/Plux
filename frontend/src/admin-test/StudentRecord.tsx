/**
 * What is saved about one test student: profile, finished courses, proof per goal topic (the engine's states on the
 * saved evidence), every check with its questions and answers, and every plan made, with the latest compared to the
 * one before it.
 */
import { useEffect, useMemo, useState } from 'react'
import { api, type StudentRecord as Record_, type TopicState } from './api'
import { planChanges } from './compare'
import MemoryList from './MemoryList'
import s from './admin-test.module.css'

const PROOF_LABEL: Record<TopicState['proof'], string> = {
  proven: 'Proven',
  practising: 'Practising',
  you_said_so: 'Course done, not checked',
  review_due: 'Review due',
  not_started: 'Not started'
}
const PROOF_ORDER: TopicState['proof'][] = ['proven', 'review_due', 'practising', 'you_said_so', 'not_started']
/** A finished course with no check yet: the engine calls it practising and offers a prove-it. */
function shown(t: TopicState): TopicState['proof'] {
  return t.proof === 'practising' && t.test_out_offered ? 'you_said_so' : t.proof
}

const GOAL_LABEL: Record<string, string> = { goal_software_engineer: 'Software engineer', goal_ai_engineer: 'AI engineer' }

export default function StudentRecord({ id, version }: { id: string; version: number }) {
  const [rec, setRec] = useState<Record_ | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<TopicState['proof'] | ''>('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    api
      .student(id)
      .then((r) => {
        setRec(r)
        setError(null)
      })
      .catch((e: Error) => setError(e.message))
  }, [id, version, reload])

  const counts = useMemo(() => {
    const c: Partial<Record<TopicState['proof'], number>> = {}
    for (const t of rec?.topics ?? []) c[shown(t)] = (c[shown(t)] ?? 0) + 1
    return c
  }, [rec])

  const planDiff = useMemo(() => {
    const plans = rec?.plans ?? []
    if (plans.length < 2) return null
    const snap = (p: (typeof plans)[number]) => ({ inputs: '', steps: p.steps.map((x) => `${x.kind}:${x.topic?.name ?? '-'}`) })
    return planChanges(snap(plans[plans.length - 2]!), snap(plans[plans.length - 1]!)).filter((c) => !c.same)
  }, [rec])

  if (error) return <p className={s.error}>{error}</p>
  if (!rec) return <p className={s.muted}>Loading the student…</p>
  const p = rec.profile
  const topics = (rec.topics ?? []).filter((t) => !filter || shown(t) === filter)

  return (
    <div className={s.detail}>
      <dl className={s.stats}>
        <div>
          <dt>Student</dt>
          <dd>
            {p.label} <span className={s.mono}>({p.id})</span>
          </dd>
        </div>
        <div>
          <dt>Goal</dt>
          <dd>{p.goal_id ? GOAL_LABEL[p.goal_id] ?? p.goal_id : '—'}</dd>
        </div>
        <div>
          <dt>Programme</dt>
          <dd>{p.programme === 'aids' ? 'AI and data science' : p.programme === 'cse' ? 'CSE' : '—'}</dd>
        </div>
        <div>
          <dt>Semesters done</dt>
          <dd>{p.semesters_done ?? '—'}</dd>
        </div>
        <div>
          <dt>Ready</dt>
          <dd>{rec.readiness != null ? `${Math.round(rec.readiness * 100)}%` : '—'}</dd>
        </div>
        <div>
          <dt>Evidence</dt>
          <dd>
            {rec.evidence.rows} facts
            {Object.keys(rec.evidence.by_source).length > 0 &&
              ` (${Object.entries(rec.evidence.by_source).map(([k, v]) => `${v} ${k}`).join(', ')})`}
          </dd>
        </div>
      </dl>

      {rec.next_step?.topic && (
        <p>
          Next step now: <strong>{rec.next_step.kind}</strong> {rec.next_step.topic.name}
          <span className={s.nodeMeta}> · {rec.next_step.course}</span>
        </p>
      )}

      <details open>
        <summary>Memory ({rec.memories.length}): what the Professor remembers, which the student can edit or delete</summary>
        <MemoryList sid={p.id} memories={rec.memories} onChange={() => setReload((r) => r + 1)} />
      </details>

      <details>
        <summary>Courses done ({rec.courses_done.length})</summary>
        <p className={s.muted}>{rec.courses_done.map((c) => `S${c.semester ?? '?'} ${c.name}`).join(' · ') || 'None.'}</p>
      </details>

      {rec.topics && (
        <details>
          <summary>
            Goal topics by proof ({rec.topics.length}):{' '}
            {PROOF_ORDER.filter((k) => counts[k]).map((k) => `${counts[k]} ${PROOF_LABEL[k].toLowerCase()}`).join(' · ')}
          </summary>
          <div className={s.chips}>
            <button className={filter === '' ? s.primary : s.secondary} onClick={() => setFilter('')}>
              All
            </button>
            {PROOF_ORDER.filter((k) => counts[k]).map((k) => (
              <button key={k} className={filter === k ? s.primary : s.secondary} onClick={() => setFilter(k)}>
                {PROOF_LABEL[k]} ({counts[k]})
              </button>
            ))}
          </div>
          <div className={s.tableWrap}>
            <table className={s.table}>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Topic</th>
                  <th>Course</th>
                  <th>Weight</th>
                  <th>Proof</th>
                  <th>Skills seen</th>
                </tr>
              </thead>
              <tbody>
                {topics.slice(0, 120).map((t) => (
                  <tr key={t.id}>
                    <td className={s.numCell}>{t.order}</td>
                    <td>{t.name}</td>
                    <td>
                      {t.course}
                      {t.semester != null ? ` · S${t.semester}` : ''}
                    </td>
                    <td>{t.weight}</td>
                    <td className={t.proof === 'proven' ? s.better : t.failing.length ? s.worse : undefined}>
                      {PROOF_LABEL[shown(t)]}
                      {t.failing.length ? ` (${t.failing.length} failing)` : ''}
                    </td>
                    <td className={s.numCell}>
                      {t.leaves_seen} / {t.leaves_total}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {topics.length > 120 && <p className={s.muted}>Showing 120 of {topics.length}.</p>}
        </details>
      )}

      <details open={rec.sessions.length > 0}>
        <summary>Checks ({rec.sessions.length})</summary>
        {rec.sessions.length === 0 && <p className={s.muted}>No checks yet.</p>}
        {rec.sessions.map((ss) => (
          <div key={ss.id} className={s.knows}>
            <span>
              <strong>{ss.kind === 'placement' ? 'Placement check' : 'Prove-it'}</strong> #{ss.id} ·{' '}
              <span className={ss.status === 'done' ? s.chipOk : ss.status === 'open' ? s.chip : s.chipWarn}>{ss.status}</span>{' '}
              <span className={s.nodeMeta}>
                {ss.attempts.filter((a) => a.correct).length} right of {ss.attempts.filter((a) => a.answered_at).length} answered
              </span>
            </span>
            <ol className={s.notes}>
              {ss.attempts.map((a) => (
                <li key={a.id}>
                  <span className={a.correct ? s.better : a.correct === false ? s.worse : s.muted}>
                    {a.correct ? '✓' : a.correct === false ? '✗' : '…'}
                  </span>{' '}
                  {a.question}
                  <span className={s.nodeMeta}>
                    {' '}
                    · answered {a.answer_text ?? '(waiting)'}
                    {a.check_detail?.expected ? ` · key ${a.check_detail.expected}` : ''}
                    {a.checked_by ? ` · checked by ${a.checked_by}` : ''}
                  </span>
                </li>
              ))}
            </ol>
          </div>
        ))}
      </details>

      <details>
        <summary>Plans made ({rec.plans.length})</summary>
        {rec.plans
          .slice()
          .reverse()
          .map((pl) => (
            <div key={pl.id}>
              <p className={s.nodeMeta}>
                Plan #{pl.id} · {new Date(pl.made_at).toLocaleString()} · ready {Math.round(pl.readiness * 100)}%
              </p>
              <ol className={s.notes}>
                {pl.steps.map((x) => (
                  <li key={x.n} className={x.preview ? s.muted : undefined}>
                    {x.kind}: {x.topic?.name ?? '—'}
                  </li>
                ))}
              </ol>
            </div>
          ))}
        {planDiff && (
          <>
            <h4>Latest plan against the one before</h4>
            {planDiff.length === 0 ? (
              <p className={s.okText}>Same steps.</p>
            ) : (
              <table className={s.table}>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Before</th>
                    <th>Now</th>
                  </tr>
                </thead>
                <tbody>
                  {planDiff.map((c) => (
                    <tr key={c.n}>
                      <td className={s.numCell}>{c.n}</td>
                      <td className={s.worse}>{c.before ?? '—'}</td>
                      <td className={s.better}>{c.after ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </>
        )}
      </details>
    </div>
  )
}
