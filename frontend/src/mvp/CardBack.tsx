/**
 * A skill card's back (review K5, C1): what you see when you open a card. The front says what the card is; the back says
 * what it takes, what you've shown so far (newest first, with how strong each piece was), where it is taught, where it
 * counts, when it next asks for a check, and one thing to do now.
 *
 * One plain element that fills whatever holds it and measures itself (its own container, sized in cqw), so the holo thread's openCard() can fly it and tilt it
 * as a single face (src/mvp/holo/). It draws no motion of its own.
 */
import { PROOF_WORD, WEIGHT_WORD, goalName, persona, skillsOf, type Proof, type Skill } from '@/base/journey'
import { ProofGlyph } from '@/base/SkillCard'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import ChalkArt from './ChalkArt'
import { actionLabel, barFor, cardAction, nextCheck } from './cardAction'
import { evidence, evidenceFor } from './evidence'

const STRENGTH = { strong: 'Strong', medium: 'Medium', weak: 'Weak' } as const

/** A small progress ring, the Plan's way of saying how far a branch has come. */
function Ring({ of, done }: { of: number; done: number }) {
  const c = 2 * Math.PI * 6
  return (
    <svg className="mv-cb-ring" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
      <circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" strokeOpacity="0.3" strokeWidth="2" />
      <circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeDasharray={`${(c * done) / Math.max(of, 1)} ${c}`} transform="rotate(-90 8 8)" />
    </svg>
  )
}

export default function CardBack({ skill, proof = skill.proof }: { skill: Skill; proof?: Proof }) {
  useTrack(evidence)
  const locked = !!skill.price && proof === 'new'
  const shown = evidenceFor(skill.id).slice(0, 3)
  const branch = persona().branches.find((b) => skillsOf(b).some((s) => s.id === skill.id) || b.more.id === skill.id)
  const inBranch = branch ? skillsOf(branch) : []
  const taught = skill.courses.filter((c) => !c.open)
  const free = skill.courses.filter((c) => c.open)
  const act = cardAction(skill, proof)

  return (
    <div className={cx('mv-cb', proof, skill.weight, { locked })} aria-label={`${skill.t}, ${locked ? 'locked' : PROOF_WORD[proof]}`}>
      <div className="mv-cb-in">
      <header className="mv-cb-head">
        <span className="mv-cb-name">
          <span className="mv-cb-weight">{WEIGHT_WORD[skill.weight]}</span>
          <b>{skill.t}</b>
          <small>
            <ProofGlyph proof={proof} />
            {locked ? 'Locked' : PROOF_WORD[proof]}
          </small>
        </span>
      </header>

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
          <p>{proof === 'new' || locked ? 'Nothing yet. Your first try starts the record.' : skill.ev}</p>
        )}
      </section>

      {(taught.length > 0 || free.length > 0 || branch) && (
        <section className="mv-cb-chips" aria-label="Where it is taught and where it counts">
          {taught.map((c) => (
            <i key={c.code} title={c.t}>
              {c.code}
            </i>
          ))}
          {free.map((c) => (
            <i key={c.code} className="free" title={`${c.t}, free to read`}>
              {c.code}
            </i>
          ))}
          {branch && (
            <i className="goal" title={`Counts toward ${goalName()}`}>
              <Ring of={inBranch.length} done={inBranch.filter((s) => s.proof === 'proven').length} />
              {branch.t}
            </i>
          )}
        </section>
      )}

      {/* the card's own drawing fills what the words leave, faintly, so a short card back isn't a hole (U2) */}
      <span className="mv-cb-art" aria-hidden="true">
        <ChalkArt id={skill.id} art={skill.art} proof={proof} locked={locked} />
      </span>

      <footer className="mv-cb-foot">
        <small>{nextCheck(skill, proof)}</small>
        <a href="#board" className={cx('pill small mv-cb-go', act.due ? 'accent' : '')}>
          {actionLabel(skill, proof)}
        </a>
      </footer>
      </div>
    </div>
  )
}
