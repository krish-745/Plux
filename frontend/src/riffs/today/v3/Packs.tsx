/**
 * Packs as a 2×2 of slots, after the lead's sketches (IMG_3053): each holds the design system's pouch (PackPouch, src/base/cards:
 * the app's foil pouch in its navy print, the tier in the crimp) with the design system's GlassBadge on its corner (how many cards are inside) and a .pill tab on its bottom
 * edge. A charging pouch rests dim, its tab counting proof-days (Count); a ready one floats, warm-lit, and its tab is
 * Open, which runs the real tear and lifts out the skill card itself (openSkillPack). The last slot waits for Sunday's pack. Hovering a
 * pouch says what's in it, under the grid. PACK-01 to PACK-09.
 */
import { useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import Count from '@/base/Count'
import { GlassBadge } from '@/base/glass'
import { activeSkills, persona } from '@/base/journey'
import { PackPouch, packReveal, cardOf, detailOf, openSkillPack, proofOf } from '@/base/cards'
import { useTrack } from '@/base/store'
import { type Pack, type Tier } from './data'
import { act, liveOn, packSkill as livePackSkill, packsOf, today } from './state'

/* the tier's metal, for the slot's own tint */
const SKIN: Record<Tier, string> = { bronze: '#c8875a', silver: '#c9d0d8', gold: '#e0b25c' }
/** The card a pack holds: a skill the student has proven (the newest proof), or the first one they're on. */
function sampleSkill() {
  const all = persona().branches.flatMap((b) => b.skills)
  return all.find((s) => s.proof === 'proven') ?? activeSkills()[0] ?? all[0]!
}
/** Live: the step's topic or the first due refresh; the sample's pick only while the backend is away. */
const packSkill = (word?: string) => (liveOn(today) ? livePackSkill(today, word) : undefined) ?? sampleSkill()
const RULE = 'Proof-days charge packs. Nothing in them expires.'

function Pouch({ p }: { p: Pack }) {
  return (
    <span className="td-pouch" aria-hidden="true">
      <PackPouch tier={p.tier} done={p.have} need={p.need} card={cardOf(packSkill(p.word))} h={172} />
      {/* the badge on its corner: how many cards are inside */}
      <GlassBadge className="td-badge">{String(p.contents.length)}</GlassBadge>
    </span>
  )
}

function Slot({ p, onHint, at, onOpen }: { p: Pack; onHint: (s: string | null) => void; at: (el: HTMLLIElement | null) => void; onOpen: (t: Tier) => void }) {
  useTrack(today)
  const st = today.packs[p.tier]
  const hint = () => onHint(liveOn(today) ? `${p.word}: ${p.every}.` : `${p.word}: ${p.contents.join(', ')}.`)
  const hover = { onPointerEnter: hint, onPointerLeave: () => onHint(null), onFocus: hint, onBlur: () => onHint(null) }
  const open = (el: HTMLElement) => {
    const skill = packSkill(p.word)
    onOpen(p.tier)
    act.openPack(p.tier)
    void openSkillPack(p.tier, cardOf(skill), proofOf(skill), el, detailOf(skill))
  }
  return (
    <li ref={at} className={cx('td-sock', st)} style={{ '--tier': SKIN[p.tier] } as CSSProperties} {...hover}>
      {st === 'ready' ? (
        <button className="td-sock-btn" onClick={(e) => open(e.currentTarget)} aria-label={`Open the ${p.word.toLowerCase()} pack`}>
          <Pouch p={p} />
          <span className="pill small accent td-tab">Open</span>
        </button>
      ) : (
        <span className="td-sock-btn" role="img" aria-label={`${p.word} pack: ${p.have} of ${p.need} proof-days`} tabIndex={0}>
          <Pouch p={p} />
          <span className="pill small ghosted td-tab td-tab-count ui-pill-meter" style={{ '--v': Math.min(1, p.have / p.need) } as CSSProperties}>
            <Count value={p.have} /><span>/{p.need}</span>
            <svg className="ui-pill-meter-ring" aria-hidden="true"><rect pathLength="1" /></svg>
          </span>
        </span>
      )}
    </li>
  )
}

export default function Packs() {
  useTrack(today)
  const [hint, setHint] = useState<string | null>(null)
  useTrack(packReveal)
  const packs = packsOf(today)
  const ready = packs.filter((p) => today.packs[p.tier] === 'ready').length
  /* An opened pack leaves the shelf once its card is put away, never as an empty slot; the rest re-rank (ready first,
     then the nearest to ready) and slide to their new places. */
  /* the pack being opened holds its place until its card has been up and put away */
  const [held, setHeld] = useState<Tier | null>(null)
  const up = useRef(false)
  useLayoutEffect(() => {
    if (packReveal.card) up.current = true
    else if (up.current) { up.current = false; setHeld(null) }
  }, [packReveal.card])
  const shown = packs.filter((p) => today.packs[p.tier] !== 'open' || held === p.tier)
    .map((p, i) => ({ p, i, rank: today.packs[p.tier] !== 'charging' ? -1 : 1 - p.have / p.need }))
    .sort((a, b) => a.rank - b.rank || a.i - b.i).map((x) => x.p)
  const els = useRef(new Map<string, HTMLLIElement>())
  const was = useRef(new Map<string, DOMRect>())
  const order = shown.map((p) => p.tier).join('|')
  useLayoutEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    for (const [k, el] of els.current) {
      const a = was.current.get(k)
      const b = el.getBoundingClientRect()
      if (a && !reduce && (a.left !== b.left || a.top !== b.top)) {
        el.animate([{ transform: `translate(${a.left - b.left}px, ${a.top - b.top}px)` }, { transform: 'none' }], { duration: 420, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
      }
      was.current.set(k, b)
    }
  }, [order])
  return (
    <section className="td-colm" aria-labelledby="td-packs">
      <header className="td-sec"><h2 id="td-packs">Packs</h2>{ready ? <span className="ui-status" data-state="needs">{ready} ready</span> : shown.length ? <span className="ui-status" data-state="idle">Charging</span> : null}</header>
      <ul className="td-shelf">
        {shown.map((p) => <Slot key={p.tier} p={p} onHint={setHint} onOpen={setHeld} at={(el) => { if (el) els.current.set(p.tier, el); else { els.current.delete(p.tier); was.current.delete(p.tier) } }} />)}
        {!liveOn(today) && <li ref={(el) => { if (el) els.current.set('sun', el) }} className="td-sock empty"><span className="td-sock-btn"><span className="td-hollow"><span className="td-sock-note">Next on Sunday</span></span><span className="pill small ghosted td-tab">in 2 days</span></span></li>}
      </ul>
      <p className="td-faint td-shelf-hint"><span key={hint ?? 'rule'}>{hint ?? RULE}</span></p>
    </section>
  )
}
