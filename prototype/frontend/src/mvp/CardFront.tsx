/**
 * A skill card's front (review K5, K7): the chalk drawing is the hero, the weight sits at the top like a rarity tag, the
 * name and the proof state (glyph and word, never colour alone) at the bottom. Hover or focus answers "what happens if
 * I click, and is it worth it now?" with a chip at the top left: a verb and a cost.
 */
import { WEIGHT_WORD, proofLabel, type Proof, type Skill } from '@/base/journey'
import { ProofGlyph } from '@/base/SkillCard'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { ChalkDepth } from './holo/HoloDepth'
import { cardAction } from './cardAction'

export default function CardFront({ skill, proof = skill.proof, onOpen, force, className, as = 'button', note, draw }: {
  skill: Skill
  proof?: Proof
  onOpen?: () => void
  /** The review page pins a state so it can be seen side by side. */
  force?: 'hover' | 'focus' | 'press'
  className?: string
  /** 'div' inside something that is already the button (the Plan grid's slot, the Home pile) */
  as?: 'button' | 'div'
  /** a word in place of the state's, e.g. onboarding's "Tap to claim" */
  note?: string
  /** draw the art in, stroke by stroke (the Proven reveal) */
  draw?: boolean
}) {
  const Tag = as
  const act = cardAction(skill, proof)
  const locked = !!skill.price && proof === 'new'
  return (
    <Tag
      type={as === 'button' ? 'button' : undefined}
      className={cx('mv-cf', proof, skill.weight, className, { locked, [`is-${force}`]: force })}
      data-needs={act.needs || undefined}
      aria-label={as === 'div' ? undefined : `${skill.t}, ${locked ? 'locked' : proofLabel(skill, proof)}. ${act.verb}, ${act.cost}`}
      onClick={onOpen}
    >
      <span className={cx('mv-cf-chip', { due: act.due })} aria-hidden="true">
        {act.verb} ·&nbsp;{act.cost.startsWith('⚡') ? <><Icon name="bolt" bold size={11} />{act.cost.slice(1)}</> : act.cost}
      </span>
      <span className="mv-cf-weight">{WEIGHT_WORD[skill.weight]}</span>
      <ChalkDepth id={skill.id} art={skill.art} proof={proof} locked={locked} className="mv-cf-art" draw={draw} />
      <span className="mv-cf-foot">
        <b>{skill.t}</b>
        <small>
          <ProofGlyph proof={proof} />
          {note ?? (locked ? 'Locked' : proofLabel(skill, proof))}
        </small>
      </span>
    </Tag>
  )
}
