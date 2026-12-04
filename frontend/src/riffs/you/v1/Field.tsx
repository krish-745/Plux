/**
 * Everything Plux knows about you, as one object: a dot for each thing it holds, filled column by column in four
 * kinds (what you proved, what you told it, what it noticed, your grades). Read off the lead's saved refs, watched
 * frame by frame (5 Dec): the storage scanner and the context window (one dense dot field, a legend that lights its
 * part and dims the rest, one line of advice and one action that resolves in place, the count ticking as it does).
 *
 * The rail's section lights its kind. Hover a dot and the readout says exactly what it is. Forget something and its
 * dots dissolve; pass a check and the new proof inks in. Nothing here is decoration: each dot is a real row.
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { useTrack } from '@/base/store'
import { BELIEFS, CLAIM, DAYS, HABITS, HEAT, proofsOn, shortDay } from './data'
import { record } from './record'
import { act, you, type SectionId } from './state'

export type Kind = 'proof' | 'said' | 'noticed' | 'grades'
export const KINDS: { k: Kind; word: string; sub: string }[] = [
  { k: 'proof', word: 'You proved', sub: 'checks, quizzes, Board work' },
  { k: 'said', word: 'You told me', sub: 'goals, plans, claims' },
  { k: 'noticed', word: 'I noticed', sub: 'how you study' },
  { k: 'grades', word: 'Your grades', sub: 'shape the plan, never proof' },
]
/** which part of the field each section is about */
const LIGHTS: Record<SectionId, Kind[]> = {
  beliefs: ['proof', 'said'], proof: ['proof'], keeps: ['said', 'noticed'], record: ['grades'], rewards: ['proof'], settings: ['noticed'],
}
const ROWS = 8
/** the kinds' colours as numbers, for the pass's canvas back (base.css: --c-pis, --brand-amber, --c-lav, --c-mar) */
export const HEX: Record<Kind, string> = { proof: '#bed599', said: '#d8a25e', noticed: '#c8b3d3', grades: '#c9742a' }

export interface Dot { id: string; kind: Kind; what: string; when?: string; hollow?: boolean }

/** the dots, from the record as it is right now */
export function useDots(): Dot[] {
  useTrack(record)
  {
    const out: Dot[] = []
    for (let i = 0; i < DAYS; i++) {
      const n = HEAT[i] ?? 0
      const on = n ? proofsOn(i) : []
      for (let k = 0; k < n; k++) {
        const p = on[k % Math.max(1, on.length)]
        out.push({ id: `p${i}-${k}`, kind: 'proof', what: p ? `${p.skill}: ${p.what}` : 'A check', when: shortDay(i) })
      }
    }
    for (const b of BELIEFS) if (record.beliefs[b.id]?.provedOn) out.push({ id: `pt-${b.id}`, kind: 'proof', what: `${nameOf(b.id)}: the 60-second check`, when: 'Today' })
    if (record.claim === 'proved') out.push({ id: 'pt-claim', kind: 'proof', what: `${CLAIM.t}: proved what you said`, when: 'Today' })
    for (const k of record.kept) {
      const noticed = /^From \d/.test(k.from)
      out.push({ id: `k-${k.id}`, kind: noticed ? 'noticed' : 'said', what: k.fact, when: k.day, hollow: k.status === 'proposed' })
    }
    if (record.claim === 'open' || record.claim === 'later') out.push({ id: 'claim', kind: 'said', what: CLAIM.said, when: CLAIM.when, hollow: true })
    for (const b of BELIEFS) { const d = record.beliefs[b.id]?.disputed; if (d) out.push({ id: `d-${b.id}`, kind: 'said', what: `${nameOf(b.id)}: you say “${d}”`, when: 'Today' }) }
    if (record.habits) out.push({ id: 'habit', kind: 'noticed', what: HABITS.line, when: `${HABITS.weeks} weeks` })
    for (const r of record.rows) if (r.grade) out.push({ id: `g-${r.id}`, kind: 'grades', what: `${r.code} ${r.t}: ${r.grade}`, when: r.term })
    /* rebuilt each render: the store changes in place (a belief's state), so a memo on it would go stale */
    return out.sort((a, b) => KINDS.findIndex((x) => x.k === a.kind) - KINDS.findIndex((x) => x.k === b.kind))
  }
}
const nameOf = (id: string) => ({ recursion: 'Recursion', bst: 'Search trees', arrays: 'Arrays', sched: 'Scheduling', git: 'Code review', graphs: 'Graphs', project: 'A deployed project' } as Record<string, string>)[id] ?? id

/** dots that just left stay a moment to dissolve; dots that just came ink in */
function useTransition(dots: Dot[]) {
  const prev = useRef<Map<string, Dot> | null>(null)
  const [leaving, setLeaving] = useState<Dot[]>([])
  const [fresh, setFresh] = useState<Set<string>>(new Set())
  useEffect(() => {
    const now = new Map(dots.map((d) => [d.id, d]))
    const was = prev.current
    if (was && was.size === now.size && [...now.keys()].every((k) => was.has(k))) return
    prev.current = now
    if (!was) return
    const gone = [...was.values()].filter((d) => !now.has(d.id))
    const came = dots.filter((d) => !was.has(d.id)).map((d) => d.id)
    if (gone.length) { setLeaving(gone); setTimeout(() => setLeaving([]), 760) }
    if (came.length) { setFresh(new Set(came)); setTimeout(() => setFresh(new Set()), 1400) }
  })
  return { leaving, fresh }
}

/** Plux's one line and its one action, most useful first. Resolves in place. */
function advice(): { line: string; go: string; to: SectionId } | null {
  const d = BELIEFS.find((b) => record.beliefs[b.id]?.disputed)
  if (d) return { line: `You and I disagree on ${nameOf(d.id)}. A minute settles it.`, go: 'Settle it', to: 'beliefs' }
  if (record.claim === 'open') return { line: `You said you know ${CLAIM.t}. Sixty seconds and it skips your plan.`, go: 'Prove it', to: 'beliefs' }
  const proposed = record.kept.filter((k) => k.status === 'proposed').length
  if (proposed) return { line: `${proposed} thing${proposed > 1 ? 's' : ''} you said ${proposed > 1 ? 'wait' : 'waits'} for your yes before I keep ${proposed > 1 ? 'them' : 'it'}.`, go: 'Look', to: 'keeps' }
  if (record.stillTrue === 'open') return { line: 'One thing I keep may be out of date.', go: 'Check it', to: 'keeps' }
  return null
}

/** `peek`: the front's view of it, the dots only, and a way over to them */
export default function Field({ peek = false }: { peek?: boolean }) {
  useTrack(you, record)
  const dots = useDots()
  const { leaving, fresh } = useTransition(dots)
  const [hover, setHover] = useState<number | null>(null)
  const [legend, setLegend] = useState<Kind | null>(null)
  const lit = legend ? [legend] : peek ? KINDS.map((x) => x.k) : LIGHTS[you.section]
  const all = useMemo(() => [...dots, ...leaving.map((d) => ({ ...d, gone: true }))], [dots, leaving])
  const cols = Math.ceil(all.length / ROWS)
  const counts = useMemo(() => Object.fromEntries(KINDS.map(({ k }) => [k, dots.filter((d) => d.kind === k).length])) as Record<Kind, number>, [dots])
  const h = hover != null ? all[hover] : null
  const a = advice()

  return (
    <section className={cx('yf', peek && 'peek')} aria-label="Everything Plux knows about you">
      <header className="yf-head">
        <p className="yf-total" data-n={dots.length}><b className="num"><Count value={dots.length} /></b><span>things I know about you</span></p>
        {!peek && <p className="yf-read" aria-live="polite">
          {h ? <><i data-k={h.kind} />{h.what}{h.when && <span className="yf-when">{h.when}</span>}</> : <span className="yf-when">Hover a dot to see what it is</span>}
        </p>}
      </header>
      <div className="yf-body">
        <div className="yf-dots" style={{ '--yf-cols': cols, '--yf-rows': ROWS } as CSSProperties} onPointerLeave={() => setHover(null)}>
          {all.map((d, i) => (
            <span
              key={d.id}
              className={cx('yf-dot', d.hollow && 'hollow', 'gone' in d && 'gone', fresh.has(d.id) && 'fresh', !lit.includes(d.kind) && 'dim', hover === i && 'on')}
              data-k={d.kind}
              style={{ '--yf-i': i % 17 } as CSSProperties}
              onPointerEnter={() => setHover(i)}
            />
          ))}
        </div>
        {!peek && <ul className="yf-legend" onPointerLeave={() => setLegend(null)}>
          {KINDS.map(({ k, word, sub }) => (
            <li key={k}>
              <button type="button" className={cx('yf-key', lit.includes(k) && 'lit')} onPointerEnter={() => setLegend(k)} onFocus={() => setLegend(k)} onBlur={() => setLegend(null)}>
                <i data-k={k} />
                <span className="yf-key-t"><b>{word}</b><span>{sub}</span></span>
                <span className="yf-key-n num"><Count value={counts[k]} /></span>
              </button>
            </li>
          ))}
        </ul>}
      </div>
      <footer className="yf-foot">
        {peek ? (
          <>
            <span className="yf-advice">On Plux’s side of the pass, for you only.</span>
            <button type="button" className="pill small matte" onClick={() => act.turn('back')}><Icon name="cycle" size={14} />Turn it over</button>
          </>
        ) : a ? (
          <>
            <span className="yf-advice">{a.line}</span>
            <button type="button" className="pill small matte" onClick={() => act.open(a.to)}>{a.go}</button>
          </>
        ) : <span className="yf-advice ok">Nothing here needs you right now.</span>}
      </footer>
    </section>
  )
}

