/**
 * A skill card's back (review K5, C1): what you see when you open a card. The front says what the card is; the back says
 * what it takes, what you've shown so far (newest first, with how strong each piece was), where it is taught, where it
 * counts, when it next asks for a check, and one thing to do now.
 *
 * One plain element that fills whatever holds it and measures itself (its own container, sized in cqw), so the holo thread's openCard() can fly it and tilt it
 * as a single face (src/mvp/holo/). It draws no motion of its own.
 */
import { WEIGHT_WORD, evidenceLine, goalName, persona, proofLabel, skillsOf, type Proof, type Skill } from '@/base/journey'
import { ProofGlyph } from '@/base/SkillCard'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import ChalkArt from './ChalkArt'
import { actionLabel, barFor, cardAction, nextCheck } from './cardAction'
import { evidence, evidenceFor } from './evidence'
import { CardTags } from './PlainCard'
import { boardHref } from '@/live/href'

const STRENGTH = { strong: 'Strong', medium: 'Medium', weak: 'Weak' } as const

/** The branch's mark in its chip: a plain dot (a part-drawn ring read as a loading spinner). */
const Dot = () => (
  <svg className="mv-cb-ring" viewBox="0 0 16 16" width="10" height="10" aria-hidden="true">
    <circle cx="8" cy="8" r="5" fill="currentColor" />
  </svg>
)

export default function CardBack({ skill, proof = skill.proof }: { skill: Skill; proof?: Proof }) {
  useTrack(evidence)
  const locked = !!skill.price && proof === 'new'
  const shown = evidenceFor(skill.id).slice(0, 3)
  const branch = persona().branches.find((b) => skillsOf(b).some((s) => s.id === skill.id) || b.more.id === skill.id)
  const inBranch = branch ? skillsOf(branch) : []
  const taught = skill.courses.filter((c) => !c.open)
  const free = skill.courses.filter((c) => c.open)
  const act = cardAction(skill, proof)
  /* what to read: the skill's own courses, the free ones first, at most two */
  const reads = [...free, ...taught].slice(0, 2)

  return (
    <div className={cx('mv-cb', proof, skill.weight, { locked, hug: !reads.length })} aria-label={`${skill.t}, ${locked ? 'locked' : proofLabel(skill, proof)}`}>
      <div className="mv-cb-in">
      <header className="mv-cb-head">
        <span className="mv-cb-name">
          {skill.weight !== 'core' && <span className="mv-cb-weight">{WEIGHT_WORD[skill.weight]}</span>}
          <b>{skill.t}</b>
          <small>
            <ProofGlyph proof={proof} />
            {locked ? 'Locked' : proofLabel(skill, proof)}
          </small>
        </span>
      </header>
      {!locked && <p className="b-ev mv-cb-ev">{evidenceLine(skill, proof)}</p>}
      <CardTags skill={skill} proof={proof} className="mv-cb-tags" />

      <section className="mv-cb-sec">
        <h3>To prove it</h3>
        <p>{barFor(skill)}</p>
      </section>

      <section className="mv-cb-sec">
        <h3>What you've shown</h3>
        {shown.length ? (
          <ol className="mv-cb-evs">
            {shown.map((e, i) => (
              <li key={i}>
                <span>{e.what}</span>
                <em className={e.strength}>{STRENGTH[e.strength]}</em>
              </li>
            ))}
          </ol>
        ) : (
          <p>{proof === 'new' || proof === 'claimed' || locked ? 'Nothing yet. Your first try starts the record.' : evidenceLine(skill, proof)}</p>
        )}
      </section>

      {reads.length > 0 && (
        <section className="mv-cb-sec">
          <h3>Resources</h3>
          <ul className="mv-cb-reads">
            {reads.map((c) => (
              <li key={c.code + c.t} className={cx({ free: c.open })}>
                <b>{c.t}</b>
                <small>
                  {c.code}
                  {c.open ? ' · free to read' : ' · your course'}
                </small>
              </li>
            ))}
          </ul>
        </section>
      )}

      {branch && (
        <section className="mv-cb-chips" aria-label="Where it counts">
          <i className="goal" title={`Counts toward ${goalName()}: ${inBranch.filter((s) => s.proof === 'proven').length} of ${inBranch.length} proven`}>
            <Dot />
            {branch.t}
          </i>
        </section>
      )}

      {/* the card's own drawing fills what the words leave, faintly, so a short card back isn't a hole (U2) */}
      <span className="mv-cb-art" aria-hidden="true">
        <ChalkArt id={skill.id} art={skill.art} proof={proof} locked={locked} />
      </span>

      <footer className="mv-cb-foot">
        <small>{nextCheck(skill, proof)}</small>
        <a href={boardHref(skill.id)} className={cx('pill small mv-cb-go', act.due ? 'accent' : '')}>
          {actionLabel(skill, proof)}
        </a>
      </footer>
      </div>
    </div>
  )
}
