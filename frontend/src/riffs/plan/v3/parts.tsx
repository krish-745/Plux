/**
 * The pieces every distance shares: a card on the trail (the design system's skill card, src/base/cards, its proof
 * word under it, never colour alone), the trail line's one grammar (behind you solid, ahead near grey, far dotted)
 * running down the page or across it, a canvas that measures its own width, a page head, and Plux's question card.
 */
import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { SkillCard, SkillCoin, cardOf, detailOf, proofOf } from '@/base/cards'
import { findSkill, type Proof as JProof, type Skill } from '@/base/journey'
import { cx } from '@/base/cx'
import { FACE, PROOF_WORD, stop } from './data'
import { act, plan } from './state'
import type { LiveCardData } from './live'
import { useTrack } from '@/base/store'
import { reloadPlan, type OutsideStep } from './api'

export type Pt = { x: number; y: number }

/** a smooth curve through points, along x (across the page) */
export function curve(p: Pt[]) {
  if (!p.length) return ''
  let d = `M ${p[0]!.x} ${p[0]!.y}`
  for (let i = 1; i < p.length; i++) {
    const a = p[i - 1]!
    const b = p[i]!
    const dx = (b.x - a.x) / 2
    d += ` C ${a.x + dx} ${a.y}, ${b.x - dx} ${b.y}, ${b.x} ${b.y}`
  }
  return d
}
/** a smooth curve through points, along y (down the page) */
export function curveV(p: Pt[]) {
  if (!p.length) return ''
  let d = `M ${p[0]!.x} ${p[0]!.y}`
  for (let i = 1; i < p.length; i++) {
    const a = p[i - 1]!
    const b = p[i]!
    const dy = (b.y - a.y) / 2
    d += ` C ${a.x} ${a.y + dy}, ${b.x} ${b.y - dy}, ${b.x} ${b.y}`
  }
  return d
}

/** Behind you solid, the near stretch ahead quiet, the far one dotted: the trail's one grammar at every distance. */
export function TrailLine({ pts, here, far, down }: { pts: Pt[]; here: number; far?: number; down?: boolean }) {
  const c = down ? curveV : curve
  const f = far ?? pts.length
  return (
    <g className="pl-line" fill="none" strokeLinecap="round">
      {f < pts.length && <path d={c(pts.slice(f - 1))} className="far" />}
      <path d={c(pts.slice(here, f))} className="ahead" />
      {here > 0 && <path d={c(pts.slice(0, here + 1))} className="behind" />}
    </g>
  )
}

/** A canvas's own width, so a trail fills its column at any desktop size. */
export function useWidth<T extends HTMLElement>(fallback = 1000) {
  const ref = useRef<T>(null)
  const [w, setW] = useState(fallback)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    setW(el.clientWidth)
    const ro = new ResizeObserver(([e]) => e && setW(Math.round(e.contentRect.width)))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

/**
 * A skill's face from the design system (src/base/cards): the skill card at 48px and up, its creature alone below that (a fan, a
 * chip). `still` keeps the foil off, since a trail holds many cards and browsers keep about 16 WebGL contexts; one card at a time
 * (the one you're on) may shine.
 */
export function Face({ id, proof, w, still = true, onOpen }: { id: string; proof: JProof; w: number; still?: boolean; onOpen?: () => void }) {
  const skill = findSkill(id)
  if (!skill) return null
  const c = cardOf(skill)
  const p = proofOf({ proof, advanced: skill.advanced })
  if (w < 48) return <SkillCoin c={c} s={Math.round(w * 1.25)} />
  return <SkillCard c={c} proof={p} size="deck" w={w} still={still} detail={detailOf({ ...skill, proof })} onOpen={onOpen} />
}

/** A card on the trail: the face, then its name and proof word. Opens its sheet. */
export function TrailCard({ id, w = 72, here, label = true, style, className }: { id: string; w?: number; here?: boolean; label?: boolean; style?: CSSProperties; className?: string }) {
  const s = stop(id)
  const skill = findSkill(id)
  if (!s || !skill) return null
  return (
    <div className={cx('pl-card', here && 'here', className)} style={{ ...style, '--cf-w': `${w}px` } as CSSProperties}>
      {w < 48 ? (
        <button type="button" className="pl-coin" aria-label={`${s.t}, ${PROOF_WORD[s.state]}`} onClick={() => act.open({ k: 'card', id })}><Face id={id} proof={FACE[s.state]} w={w} /></button>
      ) : (
        <Face id={id} proof={FACE[s.state]} w={w} still={!here} onOpen={() => act.open({ k: 'card', id })} />
      )}
      {label && (
        <span className="pl-card-label">
          <b>{s.t}</b>
          <span>{PROOF_WORD[s.state]}{s.state === 'you_said_so' ? ', you said' : ''}</span>
        </span>
      )}
    </div>
  )
}
const initials = (t: string) => t.split(/[\s/-]+/).filter((x) => /^[A-Za-z0-9]/.test(x)).slice(0, 2).map((x) => x[0]!.toUpperCase()).join('') || '?'
/** The card has its own drawn creature (not the plain initials tile). The live trail waits for every card on it to have
 *  one (lead, 6 Dec: the live trail drew topics as blank cards). */
export const hasArt = (c: LiveCardData): boolean => {
  const s = findSkill(c.id)
  return !!s && !!cardOf(s).art
}
/** A card of the student's own (a topic from their plan or model): the same face, its name and proof word. Not always a journey skill, so it opens nothing. */
export function LiveCard({ c, w = 72, here, label = true, style, className }: { c: LiveCardData; w?: number; here?: boolean; label?: boolean; style?: CSSProperties; className?: string }) {
  const skill: Skill = findSkill(c.id) ?? { id: c.id, t: c.t, art: 'bolt', weight: 'core', proof: FACE[c.state], ev: '', courses: [] }
  const card = cardOf(skill)
  const proof = proofOf({ proof: FACE[c.state], advanced: skill.advanced })
  return (
    <div className={cx('pl-card', here && 'here', className)} style={{ ...style, '--cf-w': `${w}px` } as CSSProperties}>
      {w < 48 ? <SkillCoin c={card} s={Math.round(w * 1.25)} />
        : card.art ? <SkillCard c={card} proof={proof} size="deck" w={w} still={!here} detail={detailOf({ ...skill, proof: FACE[c.state] })} />
        /* a topic with no drawn creature yet: a plain tile with its initials, not an empty art window */
        : <span className={cx('pl-plain', `p-${proof}`)} aria-hidden="true">{initials(c.t)}</span>}
      {label && (
        <span className="pl-card-label" title={c.t}>
          <b>{c.t}</b>
          <span>{PROOF_WORD[c.state]}{c.state === 'you_said_so' ? ', you said' : ''}</span>
        </span>
      )}
    </div>
  )
}
/** a card face's height for its width (the design system's card, 63:88) */
export const faceH = (w: number) => (w * 88) / 63

/** A distance's head: its title, one line under it, and its own controls at the right. */
export const Head = ({ title, sub, children }: { title: string; sub?: ReactNode; children?: ReactNode }) => (
  <header className="pl-head">
    <div className="pl-head-t"><h1 className="pl-h1">{title}</h1>{sub != null && <div className="pl-sub">{sub}</div>}</div>
    {children && <div className="pl-head-acts">{children}</div>}
  </header>
)

export const Sec = ({ title, aside, id }: { title: string; aside?: ReactNode; id: string }) => (
  <header className="pl-sec"><h2 id={id}>{title}</h2>{aside != null && <span>{aside}</span>}</header>
)

/** Plux's question: a decision, so it's its own small card with both answers on it. */
export function Ask({ q, why, yes, no, done, onUndo }: { q: string; why: string; yes: ReactNode; no?: ReactNode; done?: string | null; onUndo?: () => void }) {
  return (
    <div className={cx('pl-ask', done && 'done')}>
      <p className="pl-ask-q">{done ?? q}</p>
      {done ? onUndo && <button type="button" className="pl-link" onClick={onUndo}>Undo</button> : <>
        <p className="pl-faint">{why}</p>
        <div className="pl-ask-acts">{yes}{no}</div>
      </>}
    </div>
  )
}

/** A part of the plan that has no live answer, in place of a sample: loading until the first load settles, then that it
 *  didn't load, with a retry. `what` is lower case ("your week"). */
export function NotLoaded({ what }: { what: string }) {
  useTrack(plan)
  if (!plan.settled) return <p className="pl-faint" role="status">Loading {what}.</p>
  return (
    <p className="pl-faint" role="status">
      {what.charAt(0).toUpperCase() + what.slice(1)} didn’t load.{' '}
      <button type="button" className="pl-link" onClick={() => void reloadPlan().catch(() => {})}>Try again</button>
    </p>
  )
}

/** The week's outside steps by name, each with its first learning link to open (a new tab, outside Funda). */
export function OutsideSteps({ steps }: { steps: OutsideStep[] }) {
  return (
    <ul className="pls-list pl-outside">
      {steps.map((st) => {
        const r = st.resources?.find((x) => !!x.url)
        return (
          <li key={st.skill} className="pls-row between">
            <span className="pls-col"><b>{st.name ?? st.skill}</b>{(st.checked || st.claimed || st.done) && <span className="pls-faint">{st.checked ? 'Checked' : 'Done, you said'}</span>}</span>
            {r ? <a className="pl-link" href={r.url} target="_blank" rel="noopener noreferrer" title={r.title}>Open</a> : <span className="pls-faint">No link yet</span>}
          </li>
        )
      })}
    </ul>
  )
}
