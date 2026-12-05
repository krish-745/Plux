/**
 * The plain card (the lead's direction, 2026-11-30): a colourful object on the dark page, minimal on both sides.
 *
 *   DeckFace  what a card shows where it sits (a slot, a pile, the pack): its tint, a thin paper frame, and its own
 *             devault loop, centred (cardArt.ts). No words on it; shape and fill say how far it is proven.
 *   OpenFace  what an open card shows: the branch as an eyebrow, the mark, the skill's name large in Allo,
 *             one line on what it takes, one meta row (proof, weight, bolts, evidence), and the pattern as a band at
 *             its foot, bleeding off the frame.
 *
 * Both are in the ASCII look only (SkillCard picks); the old faces (CardFront, CardBack) stay for the other looks and
 * for the Studio's side-by-side. The proof word is always in the label, so state is never colour alone.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { PROOF_WORD, WEIGHT_WORD, earns, evidenceLine as proofEvidence, persona, proofLabel, skillsOf, type Proof, type Skill } from '@/base/journey'
import { ProofGlyph } from '@/base/SkillCard'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { tagsFor } from './tags'
import { radarOf, RADAR_WHY } from './planRules'
import './plan-more.css'
import './screens-b.css'
import { artShift, artUrl, cardArtOf, stageOf, tintOf, type Stage, type Tint } from './cardArt'
import { actionLabel, barFor, cardAction } from './cardAction'
import { evidence } from './evidence'
import './plaincard.css'
import { boardHref } from '@/live/href'

/**
 * The inks a card's art is drawn in. Each is one SVG filter: alpha from the loop's brightness (so devault's black drops
 * out), a small opening (erode then dilate) that clears the stray specks of the drift, and the colour flooded in. The
 * flood reads the palette's own CSS variables (an inline SVG inherits them from the page), so the art follows the
 * palette the student picked: the strong ink on a tint, or the tint itself on a claimed card's dark field.
 */
const PAPER_INK = 'color-mix(in srgb, var(--c-mar) 58%, #000)'
const INKS: Record<string, string> = {
  'hue-pis': 'var(--c-pis-ink)', 'hue-blue': 'var(--c-blue-ink)', 'hue-lav': 'var(--c-lav-ink)', 'hue-paper': PAPER_INK,
  'tint-pis': 'var(--c-pis)', 'tint-blue': 'var(--c-blue)', 'tint-lav': 'var(--c-lav)', 'tint-paper': 'var(--note)'
}
function ensureInks() {
  if (typeof document === 'undefined' || document.getElementById('pc-inks')) return
  const box = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  box.id = 'pc-inks'
  box.setAttribute('aria-hidden', 'true')
  box.setAttribute('style', 'position:absolute;width:0;height:0;overflow:hidden')
  box.innerHTML = Object.entries(INKS)
    .map(([k, c]) => [1, 2].map((r) => `<filter id="pc-${k}${r === 2 ? '-lg' : ''}" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 1.6 1.6 0 -0.3" result="a"/><feMorphology in="a" operator="erode" radius="${r * 0.6}" result="e"/><feMorphology in="e" operator="dilate" radius="${r * 0.6}" result="o"/><feFlood style="flood-color: ${c}"/><feComposite in2="o" operator="in"/></filter>`).join(''))
    .join('')
  document.body.appendChild(box)
}
const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * A card's art: its devault loop's poster at rest, the loop itself while the card is hovered or focused (`hover`), or
 * all the time on an open card (`always`). The video mounts on the first hover only, so a board of cards loads one small
 * image each and only the card under the pointer plays. Reduced motion keeps the poster.
 */
export function CardLoop({ art, ink, play = 'hover', className }: { art: string; ink: string; play?: 'hover' | 'always'; className?: string }) {
  const box = useRef<HTMLSpanElement>(null)
  const vid = useRef<HTMLVideoElement>(null)
  const [hot, setHot] = useState(play === 'always')
  const [woke, setWoke] = useState(play === 'always')
  const [reduce] = useState(still)
  useState(ensureInks)
  const u = artUrl(art)
  const [dx, dy] = artShift(art)
  useEffect(() => {
    if (play !== 'hover') return
    const host = box.current?.closest('.sc-slot, .stk-face, button, a, [data-drift-host]') ?? box.current?.parentElement
    if (!host) return
    const on = () => {
      setWoke(true)
      setHot(true)
    }
    const off = () => setHot(false)
    host.addEventListener('pointerenter', on)
    host.addEventListener('pointerleave', off)
    host.addEventListener('focusin', on)
    host.addEventListener('focusout', off)
    return () => {
      host.removeEventListener('pointerenter', on)
      host.removeEventListener('pointerleave', off)
      host.removeEventListener('focusin', on)
      host.removeEventListener('focusout', off)
    }
  }, [play])
  useEffect(() => {
    const v = vid.current
    if (!v) return
    if (hot && document.visibilityState !== 'hidden') v.play()?.catch(() => {})
    else v.pause()
  }, [hot, woke])
  return (
    <span ref={box} className={cx('pc-loop', className)} data-hot={hot || undefined} style={{ filter: `url(#pc-${ink}${play === 'always' ? '-lg' : ''})`, '--art-dx': `${dx}%`, '--art-dy': `${dy}%` } as CSSProperties} aria-hidden="true">
      <img className="pc-loop-still" src={u.poster} alt="" decoding="async" draggable={false} />
      {woke && !reduce && <video ref={vid} className="pc-loop-vid" src={u.mp4} muted loop playsInline preload="auto" disablePictureInPicture tabIndex={-1} />}
    </span>
  )
}

/** what ink a stage draws its art in: the strong hue on a tint, or the tint itself on a dark (unearned) field */
const inkOf = (tint: Tint, stage: Stage) => (stage === 'claimed' || stage === 'locked' ? `tint-${tint}` : `hue-${tint}`)

/** where the skill counts, by its branch's name */
function branchOf(skill: Skill) {
  return persona().branches.find((b) => skillsOf(b).some((s) => s.id === skill.id) || b.more.id === skill.id)
}

export function DeckFace({ skill, proof = skill.proof, onOpen, className, as = 'button', note }: {
  skill: Skill
  proof?: Proof
  onOpen?: () => void
  className?: string
  as?: 'button' | 'div'
  /** onboarding's word in place of the state's ("Tap to claim"): the only words a deck face ever carries */
  note?: string
}) {
  const Tag = as
  const stage = stageOf(skill, proof)
  const act = cardAction(skill, proof)
  const tint = tintOf(skill.id)
  return (
    <Tag
      type={as === 'button' ? 'button' : undefined}
      className={cx('mv-cf', 'pc', `t-${tint}`, stage, proof, className, { locked: stage === 'locked' })}
      aria-label={as === 'div' ? undefined : `${skill.t}, ${stage === 'locked' ? 'locked' : PROOF_WORD[proof]}. ${act.verb}, ${act.cost}`}
      onClick={onOpen}
    >
      <span className="pc-field">
        <CardLoop art={cardArtOf(skill)} ink={inkOf(tint, stage)} />
      </span>
      {note && <span className="pc-note">{note}</span>}
    </Tag>
  )
}


export function OpenFace({ skill, proof = skill.proof }: { skill: Skill; proof?: Proof }) {
  useTrack(evidence)
  const stage = stageOf(skill, proof)
  const tint = tintOf(skill.id)
  const branch = branchOf(skill)
  const act = cardAction(skill, proof)
  return (
    <div className={cx('pc-open', `t-${tint}`, stage, proof)} aria-label={`${skill.t}, ${stage === 'locked' ? 'locked' : proofLabel(skill, proof)}`}>
      <header className="pc-top">
        <span className="pc-eyebrow">{branch?.t ?? WEIGHT_WORD[skill.weight]}</span>{/* slop-lint: ok, the card's set line names its branch, like a trading card's set */}
        <svg className="pc-mark" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
          <path d="M8 4.5C5.5 4.5 5.5 6 5.5 8v2.2c0 1-.6 1.8-1.7 1.8 1.1 0 1.7.8 1.7 1.8V16c0 2 0 3.5 2.5 3.5M16 4.5c2.5 0 2.5 1.5 2.5 3.5v2.2c0 1 .6 1.8 1.7 1.8-1.1 0-1.7.8-1.7 1.8V16c0 2 0 3.5-2.5 3.5" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      </header>
      <h2 className="pc-title">{skill.t}</h2>
      <p className="pc-why">{barFor(skill)}</p>
      <p className="pc-meta">
        <span className="pc-proof">
          <ProofGlyph proof={proof} />
          {stage === 'locked' ? 'Locked' : proofLabel(skill, proof)}
        </span>
        {skill.weight !== 'core' && <span>{WEIGHT_WORD[skill.weight]}</span>}
        <span className="pc-bolts">
          <Icon name="bolt" bold size={11} />
          {earns(skill)}
        </span>
      </p>
      {/* MOD-08: the evidence line under the word, filled by code */}
      <p className="pc-ev b-ev">{stage === 'locked' ? 'A deeper chapter. Points open it.' : proofEvidence(skill, proof)}</p>
      <CardTags skill={skill} proof={proof} />
      <a href={boardHref(skill.id)} className={cx('pc-go', { due: act.due })}>
        {actionLabel(skill, proof)}
        <span aria-hidden="true"> →</span>
      </a>
      <span className="pc-band" aria-hidden="true">
        <CardLoop art={cardArtOf(skill)} ink={inkOf(tint, stage)} play="always" className="pc-band-art" />
      </span>
    </div>
  )
}

/** The card's tags (MOD-08, R-229): at most three, counted by code. Quiet text, never coloured chips. */
export function CardTags({ skill, proof = skill.proof, className }: { skill: Skill; proof?: Proof; className?: string }) {
  const tags = tagsFor(skill, proof)
  /* AIR-00: every card carries one static radar tag, on top of the (at most three) counted ones */
  const radar = radarOf(skill)
  return (
    <ul className={cx('b-tags', className)} aria-label="About this card">
      <li data-kind="radar" data-radar={radar} title={RADAR_WHY[radar]}>
        {radar}
      </li>
      {tags.map((t) => (
        <li key={t.kind} data-kind={t.kind}>
          {t.text}
        </li>
      ))}
    </ul>
  )
}
