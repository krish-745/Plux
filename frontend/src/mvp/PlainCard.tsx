/**
 * The plain card (the lead's direction, 2026-11-30): a colourful object on the dark page, minimal on both sides.
 *
 *   DeckFace  what a card shows where it sits (a slot, a pile, the pack): its tint, a thin paper frame, and its own
 *             mirrored pixel pattern (cardArt.ts). No words on it; shape and fill say how far it is proven.
 *   OpenFace  what an open card shows: the branch as an eyebrow, the mark, the skill's name large in Instrument Serif,
 *             one line on what it takes, one meta row (proof, weight, bolts, evidence), and the pattern as a band at
 *             its foot, bleeding off the frame.
 *
 * Both are in the ASCII look only (SkillCard picks); the old faces (CardFront, CardBack) stay for the other looks and
 * for the Studio's side-by-side. The proof word is always in the label, so state is never colour alone.
 */
import { memo } from 'react'
import { PROOF_WORD, WEIGHT_WORD, earns, persona, skillsOf, type Proof, type Skill } from '@/base/journey'
import { ProofGlyph } from '@/base/SkillCard'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { COLS, ROWS, pathsOf, patternOf, type Stage } from './cardArt'
import { actionLabel, barFor, cardAction } from './cardAction'
import { evidence, evidenceFor } from './evidence'
import './plaincard.css'

const stageOf = (skill: Skill, proof: Proof): Stage => (skill.price && proof === 'new' ? 'locked' : proof)

/** the pattern, one path per ink and fill; `band` crops it to the lower rows for the open card's foot */
export const CardArt = memo(function CardArt({ id, stage, roll = 0, className }: { id: string; stage: Stage; roll?: number; className?: string }) {
  const p = patternOf(id, roll)
  const paths = pathsOf(p, stage)
  return (
    <svg className={cx('pc-art', className)} viewBox={`0 0 ${COLS} ${ROWS}`} preserveAspectRatio="xMidYMid meet" shapeRendering="crispEdges" aria-hidden="true">
      {Object.entries(paths).map(([k, d]) => {
        const [ink, fill] = k.split('-')
        return <path key={k} className={`i${ink} ${fill}`} d={d} />
      })}
    </svg>
  )
})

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
  const tint = patternOf(skill.id).tint
  return (
    <Tag
      type={as === 'button' ? 'button' : undefined}
      className={cx('mv-cf', 'pc', `t-${tint}`, stage, proof, className, { locked: stage === 'locked' })}
      aria-label={as === 'div' ? undefined : `${skill.t}, ${stage === 'locked' ? 'locked' : PROOF_WORD[proof]}. ${act.verb}, ${act.cost}`}
      onClick={onOpen}
    >
      <span className="pc-field">
        <CardArt id={skill.id} stage={stage} />
      </span>
      {note && <span className="pc-note">{note}</span>}
    </Tag>
  )
}

/** "Proven in Sept, 1 of 3": when, and how much of the record there is */
function evidenceLine(skill: Skill, proof: Proof) {
  const all = evidenceFor(skill.id)
  if (!all.length) return proof === 'new' ? 'Not started' : skill.ev
  return `${all.length} ${all.length === 1 ? 'piece' : 'pieces'} of evidence`
}

export function OpenFace({ skill, proof = skill.proof }: { skill: Skill; proof?: Proof }) {
  useTrack(evidence)
  const stage = stageOf(skill, proof)
  const tint = patternOf(skill.id).tint
  const branch = branchOf(skill)
  const act = cardAction(skill, proof)
  return (
    <div className={cx('pc-open', `t-${tint}`, stage, proof)} aria-label={`${skill.t}, ${stage === 'locked' ? 'locked' : PROOF_WORD[proof]}`}>
      <header className="pc-top">
        <span className="pc-eyebrow">{branch?.t ?? WEIGHT_WORD[skill.weight]}</span>
        <svg className="pc-mark" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
          <path d="M8 4.5C5.5 4.5 5.5 6 5.5 8v2.2c0 1-.6 1.8-1.7 1.8 1.1 0 1.7.8 1.7 1.8V16c0 2 0 3.5 2.5 3.5M16 4.5c2.5 0 2.5 1.5 2.5 3.5v2.2c0 1 .6 1.8 1.7 1.8-1.1 0-1.7.8-1.7 1.8V16c0 2 0 3.5-2.5 3.5" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      </header>
      <h2 className="pc-title">{skill.t}</h2>
      <p className="pc-why">{barFor(skill)}</p>
      <p className="pc-meta">
        <span className="pc-proof">
          <ProofGlyph proof={proof} />
          {stage === 'locked' ? 'Locked' : PROOF_WORD[proof]}
        </span>
        {skill.weight !== 'core' && <span>{WEIGHT_WORD[skill.weight]}</span>}
        <span className="pc-bolts">
          <Icon name="bolt" bold size={11} />
          {earns(skill)}
        </span>
        <span className="pc-ev">{evidenceLine(skill, proof)}</span>
      </p>
      <a href="#board" className={cx('pc-go', { due: act.due })}>
        {actionLabel(skill, proof)}
        <span aria-hidden="true"> →</span>
      </a>
      <span className="pc-band" aria-hidden="true">
        <CardArt id={skill.id} stage={stage} className="pc-band-art" />
      </span>
    </div>
  )
}
