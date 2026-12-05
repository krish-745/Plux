'use client'
/**
 * The pack is the app's own foil pouch and its tear (src/mvp/holo: pouch.ts, Pack.tsx, pack.css): the student drags across the top
 * to rip it and the card fires up out of it. Only its print changes here, in code: navy stock, a bronze, silver or gold crimp and
 * glint, the braced plux mark, and the card's creature pressed into the front. It charges on proof-days (PACK-04) and says what's
 * inside (PACK-05). Mount <PackLayers /> once on a page that opens packs (Today already mounts both layers).
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { proxy } from 'valtio'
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
export const reveal = proxy({ card: null as null | { c: SetCard; proof: Proof; detail?: Detail; close: () => void; n: number } })
let seq = 0

function Reveal() {
  useTrack(reveal)
  const r = reveal.card
  const [out, setOut] = useState(false)
  useEffect(() => setOut(false), [r?.n])
  useEffect(() => {
    if (!r) return
    const key = (e: KeyboardEvent) => e.key === 'Escape' && done()
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })
  if (!r) return null
  function done() {
    setOut(true)
    setTimeout(() => { r!.close(); reveal.card = null }, 220)
  }
  return (
    <div className={`kp-reveal${out ? ' out' : ''}`} role="dialog" aria-label={`A new card: ${r.c.name}`}>
      <div className="kp-reveal-card"><SkillCard key={r.n} c={r.c} proof={r.proof} detail={r.detail} w={340} /></div>
      <p className="kp-reveal-cap">Click the card to turn it over</p>
      <button type="button" className="pill kp-reveal-done" onClick={done}>Keep it</button>
    </div>
  )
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
