/**
 * Studio: Pad (M23 written answer, M7; PRD 03g §2). A sheet from an answer booklet: the question printed at its head
 * with its marks and word limit, ruled lines, a margin. The student writes on the page in their own hand.
 *
 * The margin reads the page as it's written: each paragraph gets a word for what it's doing (Opening, For, Against,
 * Decision) and its count, and the tally sits at the foot. The limit is drawn on the page as a line where the 150th
 * word falls (a pencilled guess until the words get there); past it, the extra words are marked, as an examiner would.
 *
 * The moment: the examiner's pen. Hand it in and an amber line runs down the margin; each check's pin drops at its place
 * as the pen passes it, and the tally gets circled. Then the report card, the page as handed in beside it.
 * Code checks the count, the shape and the coverage (STU-02); the content read comes after and is Practised (E8).
 */
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode, type RefObject } from 'react'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { Pin, StudioBar, StudioReport, type StudioCheck } from '@/base/arena'
import { paragraphs, words } from '@/mvp/studio'
import type { GoalId } from '../data'
import { useHandIn } from '../Wait'
import type { ApiHome } from '../api'
import { PAD_QS, ROLE_WORD, feedback, padReport, roles, type PadCheck, type PadQuestion } from './pad-read'
import './pad.css'

/** the ruled line, px: the page's rules and the hand's line height are one number */
const LH = 34
/** the pen's run down the margin, ms; the report follows a beat after */
const PEN = { run: 1300, hold: 650 }
const DRAFT = (g: GoalId) => `ar1-pad-draft:${g}`

const read = (k: string) => { try { return localStorage.getItem(k) ?? '' } catch { return '' } }
const keep = (k: string, v: string) => { try { localStorage.setItem(k, v) } catch { /* private window: the page still works */ } }

export default function PadRoom({ goal, upcoming, onLeave }: { goal: GoalId; upcoming: ApiHome['upcoming']; onLeave: () => void }) {
  const q = PAD_QS[goal]
  const exam = upcoming ? (upcoming.name ? `your ${upcoming.name} exam` : 'your next exam') : null
  const { graded, send, reset } = useHandIn('pad', goal)
  const [pen, setPen] = useState(false)
  const [text, setText] = useState(() => read(DRAFT(goal)))
  const [phase, setPhase] = useState<'write' | 'marking' | 'done'>('write')
  const live = useMemo(() => padReport(text, q), [text, q])
  /* the report card shows what the server checked; the margin and the bar read the live version while writing */
  const checks: PadCheck[] = phase === 'done' && Array.isArray(graded) ? (graded as unknown as PadCheck[]) : live
  const n = words(text)

  useEffect(() => { keep(DRAFT(goal), text) }, [goal, text])
  useEffect(() => {
    if (phase !== 'marking') return
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    const t = setTimeout(() => setPen(true), reduce ? 300 : PEN.run + PEN.hold)
    return () => clearTimeout(t)
  }, [phase])
  /* the report opens once the pen has passed and the server has answered */
  useEffect(() => {
    if (phase !== 'marking' || !pen || graded === null) return
    setPen(false)
    if (graded === 'failed') { toast('The hand-in didn’t reach the server. Your page is still here.'); setPhase('write') } else setPhase('done')
  }, [phase, pen, graded])

  const hand = () => {
    if (!n) return void toast('Write something first. The page is still blank.')
    send({ text })
    setPhase('marking')
  }
  const leave = () => { onLeave(); toast(n ? 'Left the Pad. Your page stays as you left it.' : 'Left the Pad') }

  const asCells: StudioCheck[] = checks.map(({ id, label, pass, note, tried }) => ({ id, label, pass, note, tried }))

  if (phase === 'done') {
    const passed = checks.filter((c) => c.pass).length
    const miss = checks.find((c) => !c.pass)
    return (
      <main className="pd1-room is-done">
        <StudioReport
        saved="Recorded in your Arena record"
          title={passed === checks.length ? 'All five checks pass.' : missWord(miss!, n, q)}
          sub={<>{n} words in {paragraphs(text).length} paragraphs{exam ? `, for ${exam}` : ''}. Code marked the checks first. The read on content after it is Practised, so it doesn’t move a level on its own.</>}
          artefact={<Sheet q={q} text={text} checks={checks} pins mode="report" />}
          checks={asCells}
          marked={feedback(text, checks)}
          next={nextStep(miss, q)}
          acts={<button type="button" className="pill small" onClick={() => { reset(); setPhase('write') }}>Rewrite it</button>}
          onLeave={onLeave}
        />
      </main>
    )
  }

  return (
    <main className="pd1-room">
      <StudioBar
        icon="notes"
        word="Pad"
        brief={<>{upcoming && <b>{upcoming.days} days to {exam}. </b>}{q.plux}</>}
        checks={asCells}
        ready={checks.every((c) => c.pass)}
        onLeave={leave}
        onHand={phase === 'write' ? hand : undefined}
        end={n > 0 && <span className="ui-status" data-state="idle">Kept as you write</span>}
      />
      <Sheet q={q} text={text} checks={checks} onText={setText} onHand={hand} pins={phase === 'marking'} mode={phase === 'marking' ? 'marking' : 'write'} />
    </main>
  )
}

function missWord(miss: PadCheck, n: number, q: PadQuestion) {
  switch (miss.id) {
    case 'limit': return n < q.min ? `${q.min - n} words short of ${q.min}.` : `${n - q.max} words over ${q.max}.`
    case 'shape': return 'It needs a close of its own.'
    case 'for': return 'The case for is missing.'
    case 'against': return 'The case against is missing.'
    default: return 'It doesn’t land a decision yet.'
  }
}

function nextStep(miss: PadCheck | undefined, q: PadQuestion): ReactNode {
  if (!miss) return 'Tomorrow, write it again arguing the side you rejected. Same 150 words.'
  switch (miss.id) {
    case 'limit': return parseInt(miss.note ?? '0') > q.max ? `Cut to ${q.max}. Start with the sentence that only repeats the question.` : `Get to ${q.min}. Give the weaker side one more reason.`
    case 'shape': return 'Split it: one line to open, the body, then a last paragraph with your call.'
    case 'for': return 'Add a paragraph that makes the case for. Say what it buys, in plain words.'
    case 'against': return 'Add a paragraph against. Name the cost, then who pays it.'
    default: return 'End on your call. Start the last paragraph with “So I would…”.'
  }
}

interface Layout { paras: number[]; limit: number; min: number; reached: boolean; foot: number }

/** a word's place on the page: measured once the hand gets there, a pencilled guess until then */
function useLayout(write: RefObject<HTMLDivElement | null>, text: string, q: PadQuestion) {
  const [at, setAt] = useState<Layout>({ paras: [], limit: 0, min: 0, reached: false, foot: 0 })
  useLayoutEffect(() => {
    const box = write.current
    if (!box) return
    const measure = () => {
      const mirror = box.querySelector<HTMLElement>('.pd1-mirror')!
      const pad = parseFloat(getComputedStyle(mirror).paddingTop) || 0
      const top = (el: Element | undefined) => (el ? (el as HTMLElement).offsetTop : 0)
      const paras = [...mirror.querySelectorAll('[data-p]')].map((e) => top(e))
      const spans = [...mirror.querySelectorAll<HTMLElement>('[data-w]')]
      const n = spans.length
      const last = n ? top(spans[n - 1]) : pad - LH
      /* words a line, from the hand so far (the blank lines between paragraphs don't count); 10 until there's a line to go by */
      const lines = n ? (last - top(spans[0])) / LH + 1 - Math.max(0, paras.length - 1) : 0
      const wpl = lines >= 2 ? Math.min(14, Math.max(6, n / lines)) : 10
      /* the guess leaves room for the paragraphs still to come: a blank line each, four paragraphs in all */
      const gaps = Math.max(0, 3 - Math.max(0, paras.length - 1)) * LH
      const place = (k: number) => (k < n ? top(spans[k]) : last + Math.ceil((k - n + 1) / wpl) * LH + gaps) + LH
      setAt({ paras, limit: place(q.max - 1), min: place(q.min - 1), reached: n >= q.max, foot: last + LH })
    }
    measure()
    const ro = new ResizeObserver(measure)
    ro.observe(box)
    return () => ro.disconnect()
  }, [write, text, q])
  return at
}

function Sheet({ q, text, checks, onText, onHand, pins, mode }: {
  q: PadQuestion
  text: string
  checks: PadCheck[]
  onText?: (t: string) => void
  onHand?: () => void
  pins?: boolean
  mode: 'write' | 'marking' | 'report'
}) {
  const write = useRef<HTMLDivElement>(null)
  const scroll = useRef<HTMLDivElement>(null)
  const at = useLayout(write, text, q)
  const rs = roles(text)
  const ps = paragraphs(text)
  const n = words(text)
  const live = mode === 'write'

  useEffect(() => { if (mode === 'marking') scroll.current?.scrollTo({ top: 0, behavior: 'smooth' }) }, [mode])

  /* the mirror: the same words in the same hand, behind the ink, so the margin can find each paragraph and the limit */
  const mirror = useMemo(() => {
    const out: ReactNode[] = []
    let w = 0, p = 0, fresh = true
    text.split(/(\s+)/).forEach((part, i) => {
      if (!part) return
      if (/^\s+$/.test(part)) {
        if (/\n\s*\n/.test(part)) fresh = true
        out.push(part)
        return
      }
      out.push(<span key={i} data-w={w} data-p={fresh ? p++ : undefined} className={w >= q.max ? 'is-over' : undefined}>{part}</span>)
      fresh = false
      w++
    })
    out.push('​')
    return out
  }, [text, q.max])

  /* where each check's pin goes: the paragraph it read, or the tally; two on one paragraph sit side by side */
  const stacked: Record<number, number> = {}
  const pinned = checks.map((c, i) => {
    const t = c.where === 'count' ? null : (at.paras[Math.min(c.where, Math.max(0, at.paras.length - 1))] ?? 0)
    const k = t == null ? 0 : (stacked[t] = (stacked[t] ?? -1) + 1)
    return { c, i, t, k }
  })
  const runTo = Math.max(at.foot, ...at.paras, 1)
  const delay = (t: number) => (mode === 'marking' ? Math.round((t / runTo) * PEN.run) : 0)
  const tally = pinned.find((x) => x.t == null)

  return (
    <article className={cx('pd1-paper', `is-${mode}`)} style={{ '--pd1-lh': `${LH}px`, '--pd1-run': `${PEN.run}ms` } as CSSProperties}>
      <header className="pd1-head">
        <div className="pd1-head-row">
          <span>Answer booklet</span>
          <span>Studio · Pad</span>
          <span>Sheet 1 of 1</span>
        </div>
        <div className="pd1-q">
          <b>Q 1.</b>
          <p>{q.q}</p>
          <span className="pd1-marks">[{q.marks} marks]</span>
        </div>
        <p className="pd1-rubric">Write {q.min} to {q.max} words. Leave a line between paragraphs.</p>
      </header>

      <div ref={scroll} className="pd1-scroll">
        <div className="pd1-body">
          <div className="pd1-margin">
            {ps.map((para, i) => {
              const r = rs[i]!
              const quiet = r === 'point' || r === 'close'
              return (
                <span
                  key={i}
                  className={cx('pd1-note', quiet && 'is-quiet')}
                  style={{ top: at.paras[i] ?? 0 }}
                  data-tip={r === 'point' ? 'No side found yet. Say for or against in words.' : r === 'close' ? 'No call yet. Say what you’d do.' : undefined}
                >
                  <b>{ROLE_WORD[r]}</b>
                  <small>{words(para)} w</small>
                </span>
              )
            })}
            {pins && pinned.filter((x) => x.t != null).map(({ c, i, t, k }) => (
              <Pin key={c.id} n={i + 1} state={c.pass ? 'pass' : 'fail'} label={c.label} className="pd1-pin" style={{ top: t!, left: 8 + k * 25, '--pd1-at': `${delay(t!)}ms` } as CSSProperties} />
            ))}
            {mode === 'marking' && <span className="pd1-pen" aria-hidden="true" />}
          </div>

          <div ref={write} className="pd1-write">
            <div className="pd1-mirror" aria-hidden="true" style={{ minHeight: at.limit + LH * 3 }}>{mirror}</div>
            <textarea
              className="pd1-ink"
              value={text}
              readOnly={!live}
              spellCheck={live}
              tabIndex={live ? 0 : -1}
              aria-label={`Your answer: ${q.q}`}
              placeholder={'Open with your answer, in a line.\n\nThe case for.\n\nThe case against.\n\nYour call, and why.'}
              onChange={(e) => onText?.(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); onHand?.() } }}
              autoFocus={live}
            />
            <span className={cx('pd1-limit', at.reached && 'is-hit')} style={{ top: at.limit }} aria-hidden="true" />
            <span className={cx('pd1-limit-tag', at.reached && 'is-hit')} style={{ top: at.limit }} data-tip={at.reached ? `Word ${q.max}. The examiner stops reading here.` : `About where word ${q.max} lands, at your pace`}>{q.max} words</span>
            <span className="pd1-min-tag" style={{ top: at.min }} data-tip={`About where word ${q.min} lands`}>{q.min}</span>
          </div>
        </div>
      </div>

      <footer className="pd1-foot">
        <span className={cx('pd1-tally', n > q.max && 'is-over', n >= q.min && n <= q.max && 'is-in')} aria-live="polite">
          <b>{n}</b> / {q.min}–{q.max} words
          {mode !== 'write' && (
            <svg className="pd1-circle" viewBox="0 0 160 44" preserveAspectRatio="none" aria-hidden="true">
              <path d="M150 20 C 152 6, 40 2, 14 12 C -6 20, 8 40, 70 41 C 128 42, 158 32, 146 14" pathLength={1} />
            </svg>
          )}
          {pins && tally && <Pin n={tally.i + 1} state={tally.c.pass ? 'pass' : 'fail'} label={tally.c.label} className="pd1-pin is-tally" style={{ '--pd1-at': `${mode === 'marking' ? PEN.run : 0}ms` } as CSSProperties} />}
        </span>
        {live && <span className="pd1-hint"><kbd className="ui-kbd">⌘</kbd><kbd className="ui-kbd">↵</kbd> hands it in</span>}
      </footer>
    </article>
  )
}
