'use client'
/**
 * The skill card: the one collectible in the app. Pokémon anatomy on the app's stock: a big art window, the clay creature on its own
 * layer that lifts off the card as it tilts, the name on a plate in front of the art, level as three bars, the checks where the
 * attacks sit, three fixed slots. The back is the Board's chalkboard: the creature in chalk and the card's record.
 * Proof is the rarity, and each rung changes the build: chalk sketch, colour, faded, family band with shard foil, gold full art.
 * Colour means family, never proof. Its art is a skill's alone: no task, room or pack draws it (TaskCard, Pack, Place have their own).
 */
import type { CSSProperties } from 'react'
import FoilCard from './FoilCard'
import { sampleDetail } from './sample'
import type { SetCard } from './set'
import './cards.css'

export type Proof = 'new' | 'progress' | 'shaky' | 'proven' | 'advanced'
export type CardSize = 'full' | 'deck'
export type Detail = { moves: string[]; done: number; foot: [string, string][]; course: string; record: string[]; next: string }

export const PROOF_WORD: Record<Proof, string> = { new: 'Not started', progress: 'In progress', shaky: 'Shaky', proven: 'Proven', advanced: 'Proven · Advanced' }
export const PROOFS: Proof[] = ['new', 'progress', 'shaky', 'proven', 'advanced']
const LEVEL: Record<Proof, number> = { new: 0, progress: 1, shaky: 1, proven: 2, advanced: 3 }
const LEVEL_WORD = ['Not started', 'Beginner', 'Intermediate', 'Advanced']

export const skillArt = (c: SetCard) => `/assets/cards/skills/${c.id}.webp`
export const skillChalk = (c: SetCard) => `/assets/cards/chalk/${c.id}.webp`
const bg = (c: SetCard) => `/assets/cards/bg/${c.family}.webp`

/** Proof as a shape, so it reads without colour: empty circle, circle, faded circle, diamond, gold star. */
export const ProofMark = ({ proof }: { proof: Proof }) => <i className={`kc-mark m-${proof}`} role="img" aria-label={PROOF_WORD[proof]} />

function Plate({ c, proof, size }: { c: SetCard; proof: Proof; size: CardSize }) {
  return (
    <div className={`kc-plate s-${size}`}>
      <b>{c.name}</b>
      {size === 'full' ? (
        <span className="kc-pips" data-tip={LEVEL_WORD[LEVEL[proof]]} aria-label={LEVEL_WORD[LEVEL[proof]]}>
          {[1, 2, 3].map((n) => <i key={n} className={n <= LEVEL[proof] ? 'on' : ''} />)}
        </span>
      ) : (
        <ProofMark proof={proof} />
      )}
    </div>
  )
}

function Lower({ d, proof }: { d: Detail; proof: Proof }) {
  return (
    <div className="kc-low">
      <ul className="kc-moves">
        {d.moves.map((m, i) => <li key={m} className={i < d.done ? 'done' : ''}><span className="kc-got" />{m}</li>)}
      </ul>
      <dl className="kc-foot">
        {d.foot.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
      </dl>
      <div className="kc-line"><span>{d.course}</span><span className="kc-set"><ProofMark proof={proof} /></span></div>
    </div>
  )
}

function Back({ c, d, proof }: { c: SetCard; d: Detail; proof: Proof }) {
  return (
    <div className={`kc-back p-${proof}`}>
      <img className="kc-back-art" src={skillChalk(c)} alt="" draggable={false} />
      <b className="kc-back-name">{c.name}</b>
      <span className="kc-back-word">{PROOF_WORD[proof]}</span>
      <ul className="kc-back-record">
        {d.record.length ? d.record.map((r) => <li key={r}>{r}</li>) : <li className="none">Nothing proven yet</li>}
      </ul>
      <p className="kc-back-next">Next: {d.next}</p>
    </div>
  )
}

type Box = { top: string; left: string; right: string; height: string }
type Look = { win: Box; pop: Box; lift: number }
const b = (top: number, side: number, height: number): Box => ({ top: `${top}%`, left: `${side}%`, right: `${side}%`, height: `${height}%` })

const LOOK: Record<CardSize, Record<Proof, Look>> = {
  full: {
    new: { win: b(4.5, 4.5, 52), pop: b(6, 6, 48), lift: 2 },
    progress: { win: b(4.5, 4.5, 52), pop: b(8, 9, 44), lift: 14 },
    shaky: { win: b(4.5, 4.5, 52), pop: b(8, 9, 44), lift: 14 },
    proven: { win: b(4.5, 4.5, 52), pop: b(-9, -2, 64), lift: 22 },
    advanced: { win: b(0, 0, 100), pop: b(-13, -7, 72), lift: 30 },
  },
  deck: {
    new: { win: b(5, 5, 74), pop: b(8, 4, 66), lift: 1 },
    progress: { win: b(5, 5, 74), pop: b(10, 9, 60), lift: 6 },
    shaky: { win: b(5, 5, 74), pop: b(10, 9, 60), lift: 6 },
    proven: { win: b(5, 5, 74), pop: b(-8, 0, 86), lift: 10 },
    advanced: { win: b(0, 0, 100), pop: b(-12, -6, 92), lift: 14 },
  },
}

/**
 * `still` turns the foil off (a grid of many cards: browsers keep about 16 WebGL contexts). `size="full"` turns over to the back on
 * click unless `onOpen` is given; `detail` comes from the backend's card shape, the sample stands in without it.
 */
export function SkillCard({ c, proof, size = 'full', w, still, detail, onOpen }: { c: SetCard; proof: Proof; size?: CardSize; w: number; still?: boolean; detail?: Detail; onOpen?: () => void }) {
  const foil = !still && (proof === 'proven' || proof === 'advanced')
  const look = LOOK[size][proof]
  const d = detail ?? sampleDetail(c, proof)
  return (
    <div className={`kc-hold fam-${c.family} p-${proof} s-${size}`} style={{ '--w': `${w}px` } as CSSProperties}>
      <FoilCard
        image={bg(c)}
        pop={c.art ? (proof === 'new' ? skillChalk(c) : skillArt(c)) : undefined}
        preset={proof === 'advanced' ? 'gold' : 'shards'}
        foil={foil}
        intensity={proof === 'advanced' ? 0.7 : 0.8}
        edgeSparkle={foil ? 0.6 : 0}
        glare={0.35}
        width={w}
        radius={size === 'full' ? 16 : Math.max(6, Math.round(w * 0.085))}
        tiltMax={size === 'full' ? 14 : 10}
        idle={size === 'full'}
        popLift={look.lift}
        window={look.win}
        popBox={look.pop}
        over={<Plate c={c} proof={proof} size={size} />}
        back={size === 'full' && !onOpen ? <Back c={c} d={d} proof={proof} /> : undefined}
        onOpen={onOpen}
        alt={`${c.name}, ${PROOF_WORD[proof]}${size === 'full' && !onOpen ? '. Click to turn over' : ''}`}
      >
        {size === 'full' ? <Lower d={d} proof={proof} /> : null}
      </FoilCard>
    </div>
  )
}

/** The skill's coin: its art alone in a family-rimmed coin, for 20 to 48px places (a task card's corner, a room, a trail fan). */
export const SkillCoin = ({ c, s, title }: { c: SetCard; s: number; title?: boolean }) => (
  <span className={`kc-chip fam-${c.family}`} style={{ width: s, height: s }} title={title ? c.name : undefined}>
    {c.art ? <img src={skillArt(c)} alt="" draggable={false} /> : null}
  </span>
)
