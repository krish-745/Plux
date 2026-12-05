/**
 * Packs as a 2×2 of slots, after the lead's sketches (IMG_3053): each holds the design system's pouch (PackPouch, src/base/cards:
 * the app's foil pouch in its navy print, the tier in the crimp) with the design system's GlassBadge on its corner (how many cards are inside) and a .pill tab on its bottom
 * edge. A charging pouch rests dim, its tab counting proof-days (Count); a ready one floats, warm-lit, and its tab is
 * Open, which runs the real tear and lifts out the skill card itself (openSkillPack). The last slot waits for Sunday's pack. Hovering a
 * pouch says what's in it, under the grid. PACK-01 to PACK-09.
 */
import { useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import Count from '@/base/Count'
import { GlassBadge } from '@/base/glass'
import { activeSkills, persona } from '@/base/journey'
import { PackPouch, cardOf, detailOf, openSkillPack, proofOf } from '@/base/cards'
import { useTrack } from '@/base/store'
import { PACKS, type Pack, type Tier } from './data'
import { act, today } from './state'

/* the tier's metal, for the slot's own tint */
const SKIN: Record<Tier, string> = { bronze: '#c8875a', silver: '#c9d0d8', gold: '#e0b25c' }
/** The card a pack holds: a skill the student has proven (the newest proof), or the first one they're on. */
function packSkill() {
  const all = persona().branches.flatMap((b) => b.skills)
  return all.find((s) => s.proof === 'proven') ?? activeSkills()[0] ?? all[0]!
}
const RULE = 'Proof-days charge packs. Nothing in them expires.'

function Pouch({ p }: { p: Pack }) {
  return (
    <span className="td-pouch" aria-hidden="true">
      <PackPouch tier={p.tier} done={p.have} need={p.need} card={cardOf(packSkill())} h={172} />
      {/* the badge on its corner: how many cards are inside */}
      <GlassBadge className="td-badge">{String(p.contents.length)}</GlassBadge>
    </span>
  )
}

function Slot({ p, onHint }: { p: Pack; onHint: (s: string | null) => void }) {
  useTrack(today)
  const st = today.packs[p.tier]
  const hint = () => onHint(st === 'open' ? `${p.word}: opened.` : `${p.word}: ${p.contents.join(', ')}.`)
  const hover = { onPointerEnter: hint, onPointerLeave: () => onHint(null), onFocus: hint, onBlur: () => onHint(null) }
  if (st === 'open') {
    return <li className="td-sock empty" {...hover}><span className="td-sock-btn"><span className="td-hollow"><span className="td-sock-note"><span className="ui-status" data-state="done">{p.word} opened</span></span></span></span></li>
  }
  const open = (el: HTMLElement) => {
    const skill = packSkill()
    act.openPack(p.tier)
    void openSkillPack(p.tier, cardOf(skill), proofOf(skill), el, detailOf(skill))
  }
  return (
    <li className={cx('td-sock', st)} style={{ '--tier': SKIN[p.tier] } as CSSProperties} {...hover}>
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
  const ready = PACKS.filter((p) => today.packs[p.tier] === 'ready').length
  return (
    <section className="td-colm" aria-labelledby="td-packs">
      <header className="td-sec"><h2 id="td-packs">Packs</h2>{ready ? <span className="ui-status" data-state="needs">{ready} ready</span> : <span className="ui-status" data-state="idle">Charging</span>}</header>
      <ul className="td-shelf">
        {PACKS.map((p) => <Slot key={p.tier} p={p} onHint={setHint} />)}
        <li className="td-sock empty"><span className="td-sock-btn"><span className="td-hollow"><span className="td-sock-note">Next on Sunday</span></span><span className="pill small ghosted td-tab">in 2 days</span></span></li>
      </ul>
      <p className="td-faint td-shelf-hint"><span key={hint ?? 'rule'}>{hint ?? RULE}</span></p>
    </section>
  )
}
