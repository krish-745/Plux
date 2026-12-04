'use client'
/**
 * The two cards of a match. The opponent is Today's own card (the plain card's tint and its live art loop) held in the
 * holo card, so it turns in the light like every card the student owns. The student's side is their pass from
 * onboarding (badge.ts), the same card on the same stock: two cards facing each other, never an avatar and a list.
 */
import { useEffect, useMemo, useState, type CSSProperties } from 'react'
import HoloCard from '@/mvp/holo/HoloCard'
import { CardLoop } from '@/mvp/PlainCard'
import { cx } from '@/base/cx'
import { back, fontsReady, front, type CardFace } from '@/riffs/onboarding/v4/badge'
import type { Opponent } from './types'
import '@/mvp/holo/holo.css'
import '@/mvp/plaincard.css'
import './arena-kit.css'

/** The opponent. A click turns it over: its back is the brief, in its own colours, the way an open skill card reads. */
export function OpponentCard({ o, w = 248, lean = 0, live = true, className }: { o: Opponent; w?: number; lean?: number; live?: boolean; className?: string }) {
  const [turned, setTurned] = useState(false)
  return (
    <button type="button" className={cx('ak-card', className)} style={{ '--ak-w': `${w}px`, '--ak-lean': `${lean}deg` } as CSSProperties} aria-pressed={turned} aria-label={turned ? `${o.title}: turn back` : `${o.title}: turn over for the brief`} data-tip={turned ? undefined : 'Turn it over'} onClick={() => setTurned((t) => !t)}>
      <HoloCard foil="art" active={live} flipped={turned} edge={`color-mix(in srgb, var(--c-${o.tint === 'paper' ? 'mar' : o.tint}) 45%, #000)`}
        back={
          <span className={cx('ak-back', `t-${o.tint}`)}>
            <b>{o.title}</b>
            <span className="ak-back-who">{o.who}</span>
            <span className="ak-back-brief">{o.brief}</span>
            <span className="ak-back-foot">{o.mins} min</span>
          </span>
        }>
        <span className={cx('mv-cf pc proven ak-face', `t-${o.tint}`)} style={{ '--cf-w': `${w}px` } as CSSProperties}>
          <span className="pc-field">
            <CardLoop art={o.art} ink={`hue-${o.tint}`} play={live ? 'always' : 'hover'} />
          </span>
        </span>
      </HoloCard>
    </button>
  )
}

/** The student's pass, flat: the face onboarding drew, on the same holo card so the two sides turn alike. Its back is
 *  Plux's side of the pass (badge.ts back) with the counts a match is about: solved alone, the sprint ghost. */
export function YouCard({ face, facts, w = 248, lean = 0, className }: { face: CardFace; facts?: string[]; w?: number; lean?: number; className?: string }) {
  const [ready, setReady] = useState(false)
  const [turned, setTurned] = useState(false)
  useEffect(() => void fontsReady().then(() => setReady(true)), [])
  const key = JSON.stringify(face)
  const img = useMemo(() => (ready ? front(face) : null), [ready, key])
  const rear = useMemo(() => (ready ? (back as (b?: { line?: string; facts?: string[] }) => string)({ line: 'Your record, not anyone else’s', facts }) : null), [ready, facts?.join()])
  return (
    <button type="button" className={cx('ak-card is-you', className)} style={{ '--ak-w': `${w}px`, '--ak-lean': `${lean}deg` } as CSSProperties} aria-pressed={turned} aria-label={turned ? 'Your pass: turn back' : `Your pass, ${face.name ?? 'you'}: turn over`} data-tip={turned ? undefined : 'Turn it over'} onClick={() => setTurned((t) => !t)}>
      <HoloCard foil="none" edge="#141414" flipped={turned} back={<span className="ak-pass-box"><span className="ak-pass" style={rear ? { backgroundImage: `url(${rear})` } : undefined} /></span>}>
        {/* one box deeper: the holo card lifts its first child's fill under the foil, which would re-crop the face */}
        <span className="ak-pass-box"><span className="ak-pass" style={img ? { backgroundImage: `url(${img})` } : undefined} /></span>
      </HoloCard>
    </button>
  )
}

/** A small card for racks and results: the face only, its loop playing while hovered. */
export function MiniCard({ o, w = 72 }: { o: Pick<Opponent, 'art' | 'tint'>; w?: number }) {
  return (
    <span className={cx('mv-cf pc proven ak-mini', `t-${o.tint}`)} style={{ '--cf-w': `${w}px` } as CSSProperties}>
      <span className="pc-field">
        <CardLoop art={o.art} ink={`hue-${o.tint}`} />
      </span>
    </span>
  )
}
