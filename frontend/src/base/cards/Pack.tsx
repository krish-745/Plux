'use client'
/**
 * The pack is the app's own foil pouch and its tear (src/mvp/holo: pouch.ts, Pack.tsx, pack.css): the student drags across the top
 * to rip it and the card fires up out of it. Only its print changes here, in code: navy stock, a bronze, silver or gold crimp and
 * glint, the braced plux mark, and the card's creature pressed into the front. It charges on proof-days (PACK-04) and says what's
 * inside (PACK-05). Mount <PackLayers /> once on a page that opens packs (Today already mounts both layers).
 */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { proxy, ref } from 'valtio'
import { useTrack } from '../store'
import PackLayer, { openPack } from '@/mvp/holo/Pack'
import OpenCardLayer from '@/mvp/holo/OpenCard'
import { SkillCard, skillArt, PROOF_WORD, type Detail, type Proof } from './SkillCard'
import type { SetCard } from './set'
import '@/mvp/holo/holo.css'
import '@/mvp/holo/pack.css'
import './cards.css'

export type Tier = 'bronze' | 'silver' | 'gold'
export const TIER_WORD: Record<Tier, string> = { bronze: 'Bronze', silver: 'Silver', gold: 'Gold' }
/** What each tier holds, in the student's words (03d:36-38). */
export const TIER_HOLDS: Record<Tier, string> = {
  bronze: 'Insider cards, a hard one, maybe a cosmetic',
  silver: 'A quest, an elite insider card, a streak freeze, a cosmetic',
  gold: 'A boss challenge, a foil card, a role play, your month',
}
/** the stock is navy for every tier; the tier is the crimp's metal */
const STOCK = '#1d2338'
const METAL: Record<Tier, string> = { bronze: '#c8875a', silver: '#c9d0d8', gold: '#e0b25c' }

/** The card out of a torn pack: the skill card itself, full size, the one you click to turn over. */
/** the opened card, while it's up; a shelf waits for it to close before it tidies itself */
export const reveal = proxy({ card: null as null | { c: SetCard; proof: Proof; detail?: Detail; close: () => void; n: number; word?: string; lone?: boolean; from?: Element | null } })
let seq = 0

/* where a picked-up card came from: the last thing pressed, so a card flies out of its place and back into it */
let pressed: Element | null = null
if (typeof window !== 'undefined') addEventListener('pointerdown', (e) => { pressed = e.target instanceof Element ? e.target : null }, true)
const placeOf = (el: Element | null) => (el?.closest('.kc-hold, .kt-hold, button, [role="button"]') ?? null) as Element | null

/** the move between the card at full size and its place on the page: centre to centre, scaled by width */
function between(card: HTMLElement, from: Element) {
  const a = card.getBoundingClientRect()
  const b = from.getBoundingClientRect()
  if (!b.width || !a.width) return null
  const k = b.width / a.width
  return `translate(${b.left + b.width / 2 - (a.left + a.width / 2)}px, ${b.top + b.height / 2 - (a.top + a.height / 2)}px) scale(${k})`
}
const FLY = 'cubic-bezier(0.22, 1, 0.36, 1)'
/* an element rides in the store untouched (valtio would try to proxy a DOM node) */
const wrapEl = (el: Element | null) => (el ? ref(el) : null)

function Reveal() {
  useTrack(reveal)
  const r = reveal.card
  const [out, setOut] = useState(false)
  const hold = useRef<HTMLDivElement>(null)
  useEffect(() => setOut(false), [r?.n])
  /* picked up: the card flies out of its place to the middle */
  useLayoutEffect(() => {
    const el = hold.current
    if (!r?.from || !el || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const t = between(el, r.from)
    if (t) el.animate([{ transform: t, opacity: 0.6 }, { transform: 'none', opacity: 1 }], { duration: 460, easing: FLY })
  }, [r?.n])
  useEffect(() => {
    if (!r) return
    const key = (e: KeyboardEvent) => e.key === 'Escape' && done()
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })
  if (!r) return null
  function done() {
    const el = hold.current
    const from = r!.from && r!.from.isConnected ? r!.from : null
    const t = el && from && !matchMedia('(prefers-reduced-motion: reduce)').matches ? between(el, from) : null
    setOut(true)
    if (el && t) {
      el.closest('.kp-reveal')?.classList.add('home')
      /* put back: it flies home and lands in its place */
      el.animate([{ transform: 'none', opacity: 1 }, { transform: t, opacity: 1, offset: 0.85 }, { transform: t, opacity: 0 }], { duration: 420, easing: FLY, fill: 'forwards' })
        .onfinish = () => { r!.close(); reveal.card = null }
      return
    }
    setTimeout(() => { r!.close(); reveal.card = null }, 220)
  }
  return (
    <div className={`kp-reveal${out ? ' out' : ''}${r.lone ? ' lone' : ''}`} role="dialog" aria-label={r.lone ? r.c.name : `A new card: ${r.c.name}`}>
      {r.lone && <button type="button" className="kp-scrim" aria-label="Put it back" onClick={done} />}
      <div ref={hold} className={`kp-reveal-card${r.from ? ' flown' : ''}`}><SkillCard key={r.n} c={r.c} proof={r.proof} detail={r.detail} w={340} /></div>
      <p className="kp-reveal-cap">Click the card to turn it over</p>
      <button type="button" className="pill kp-reveal-done" onClick={done}>{r.word ?? 'Keep it'}</button>
    </div>
  )
}

/** Any skill card, picked up off a page: the same full face as a pack's, over a dimmed page; tilt it, turn it, put it back. */
export function openSkillCard(c: SetCard, proof: Proof, detail?: Detail) {
  reveal.card = { c, proof, detail, close: () => {}, n: ++seq, word: 'Put it back', lone: true, from: wrapEl(placeOf(pressed)) }
}

export const PackLayers = () => <><PackLayer /><OpenCardLayer /><Reveal /></>

/** Opens the pouch with this skill card inside. `home` is the shelf slot it came from; `detail` is the student's own (detailOf). */
export function openSkillPack(tier: Tier, c: SetCard, proof: Proof, home?: Element | null, detail?: Detail) {
  return openPack(null, {
    home: home ?? null,
    card: {
      front: null,
      onTorn: (close) => { reveal.card = { c, proof, detail, close, n: ++seq } },
      label: `${c.name}, ${PROOF_WORD[proof]}`,
      mark: `${TIER_WORD[tier]} pack`,
      series: c.name,
      count: '1 card',
      skin: STOCK,
      look: `pk-funda t-${tier}`,
      emboss: c.art ? `<img src="${skillArt(c)}" alt="" draggable="false">` : undefined,
      colors: [METAL[tier], `color-mix(in srgb, ${METAL[tier]} 60%, white)`, '#f4f1ec', '#d8a25e'],
    },
  })
}

/** The pouch alone, still, for a screen's own shelf (Today's 2×2): the same print as the tear. */
export function PackPouch({ tier, done, need, card, h = 172 }: { tier: Tier; done: number; need: number; card: SetCard; h?: number }) {
  const ready = done >= need
  return (
    <span className={`kp-pouch pk-funda t-${tier}`} style={{ '--kp-h': `${h}px` } as CSSProperties} aria-hidden="true">
      <span className="pk-skin pk-front" style={{ '--pack': STOCK } as CSSProperties}>
        <span className="pk-series">{ready ? 'Ready' : `${done} of ${need} days`}</span>
        <b className="pk-mark">{TIER_WORD[tier]} pack</b>
        {card.art ? <span className="pk-emboss"><img src={skillArt(card)} alt="" draggable={false} /></span> : null}
        <span className="pk-foot pk-l">plux</span>
        <span className="pk-foot pk-r">1 card</span>
      </span>
    </span>
  )
}

/** The pouch on a shelf: the same print, still. Charging rests dim with its proof-days; ready lifts and opens on click. */
export function Pack({ tier, done, need, card, proof = 'proven', h = 200 }: { tier: Tier; done: number; need: number; card: SetCard; proof?: Proof; h?: number }) {
  const ready = done >= need
  return (
    <div className={`kp-hold t-${tier}${ready ? ' ready' : ''}`}>
      <button type="button" className="kp-shelf" disabled={!ready} onClick={(e) => void openSkillPack(tier, card, proof, e.currentTarget)}
        aria-label={ready ? `${TIER_WORD[tier]} pack, ready. Open it` : `${TIER_WORD[tier]} pack, ${done} of ${need} proof-days`}>
        <PackPouch tier={tier} done={done} need={need} card={card} h={h} />
      </button>
      <p className="kp-holds">{TIER_HOLDS[tier]}</p>
    </div>
  )
}
