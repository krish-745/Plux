/**
 * The pieces every distance shares: a card on the trail (the plain card face from src/mvp/PlainCard.tsx, its proof
 * word under it, never colour alone), the trail line's one grammar (behind you solid, ahead near grey, far dotted)
 * running down the page or across it, a canvas that measures its own width, a page head, and Plux's question card.
 */
import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { DeckFace } from '@/mvp/PlainCard'
import { findSkill, type Skill } from '@/base/journey'
import { cx } from '@/base/cx'
import { FACE, PROOF_WORD, stop } from './data'
import { act } from './state'
import type { LiveCardData } from './live'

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

/** A card on the trail: the face, then its name and proof word. Opens its sheet. */
export function TrailCard({ id, w = 72, here, label = true, style, className }: { id: string; w?: number; here?: boolean; label?: boolean; style?: CSSProperties; className?: string }) {
  const s = stop(id)
  const skill = findSkill(id)
  if (!s || !skill) return null
  return (
    <div className={cx('pl-card', here && 'here', className)} style={{ ...style, '--cf-w': `${w}px` } as CSSProperties}>
      <DeckFace skill={skill} proof={FACE[s.state]} onOpen={() => act.open({ k: 'card', id })} />
      {label && (
        <span className="pl-card-label">
          <b>{s.t}</b>
          <span>{PROOF_WORD[s.state]}{s.state === 'you_said_so' ? ', you said' : ''}</span>
        </span>
      )}
    </div>
  )
}
/** A card of the student's own (a topic from their plan or model): the same face, its name and proof word. Not a journey skill, so it opens nothing. */
export function LiveCard({ c, w = 72, here, label = true, style, className }: { c: LiveCardData; w?: number; here?: boolean; label?: boolean; style?: CSSProperties; className?: string }) {
  const skill: Skill = { id: c.id, t: c.t, art: 'bolt', weight: 'core', proof: FACE[c.state], ev: '', courses: [] }
  return (
    <div className={cx('pl-card', here && 'here', className)} style={{ ...style, '--cf-w': `${w}px` } as CSSProperties}>
      <DeckFace skill={skill} proof={FACE[c.state]} as="div" />
      {label && (
        <span className="pl-card-label">
          <b>{c.t}</b>
          <span>{PROOF_WORD[c.state]}{c.state === 'you_said_so' ? ', you said' : ''}</span>
        </span>
      )}
    </div>
  )
}
/** a card face's height for its width (64:86) */
export const faceH = (w: number) => (w * 86) / 64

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
