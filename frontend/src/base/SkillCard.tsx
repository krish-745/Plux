/** A skill you can hold. What it looks like says how far it has been proven, so a card you only claimed never looks like one you earned. */
import Dim from './Dim'
import Icon from './Icon'
import { PROOF_WORD, WEIGHT_WORD, earns, maths, type Proof, type Skill } from './journey'
import { cx } from './cx'

export default function SkillCard({ skill, big, proof, note }: { skill: Skill; big?: boolean; proof?: Proof; note?: string }) {
  const shown = proof ?? skill.proof
  return (
    <div className={cx('sc', shown, skill.weight, { big })}>
      <span className="sc-top">
        <span className="sc-pts">
          <Icon name="bolt" bold size={12} />
          {earns(skill)}
        </span>
        <em>{WEIGHT_WORD[skill.weight]}</em>
      </span>
      <span className="sc-art">
        <Dim name={skill.art} size={96} />
      </span>
      <span className="sc-foot">
        <b>{skill.t}</b>
        <small>{note ?? PROOF_WORD[shown]}</small>
      </span>
      {big && (
        <span className="sc-more">
          <span>{skill.ev}</span>
          <span className="sc-sum">{maths(skill)} a check</span>
          {skill.courses.length > 0 && (
            <span className="sc-courses">
              {skill.courses.map((c) => (
                <i key={c.code + c.t}>{c.code}</i>
              ))}
            </span>
          )}
          <a href="#board" className="pill small dark sc-go">
            {shown === 'fading' ? 'Review' : shown === 'new' ? 'Start' : 'Practise'}
          </a>
        </span>
      )}
    </div>
  )
}
