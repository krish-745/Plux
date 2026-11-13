/** A skill you can hold. What it looks like says how far it has been proven, so a card you only claimed never looks like one you earned. */
import Dim from './Dim'
import Icon from './Icon'
import { PROOF_WORD, WEIGHT_WORD, earns, maths, type Proof, type Skill } from './journey'
import { cx } from './cx'
import { useMvp } from '@/mvp/edition'
import { evidence, evidenceFor } from '@/mvp/evidence'
import { useTrack } from './store'

/** /mvp: one small glyph per proof state, drawn like the icon set (24 grid, 1.75 stroke, round caps), always next to its word. */
export function ProofGlyph({ proof }: { proof: Proof }) {
  const ring = <circle cx="12" cy="12" r="8.25" />
  return (
    <svg className="sc-glyph" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {proof === 'new' && ring}
      {proof === 'claimed' && <circle cx="12" cy="12" r="8.25" strokeDasharray="2.5 3" />}
      {proof === 'practising' && (
        <>
          {ring}
          <path d="M12 3.75a8.25 8.25 0 0 1 0 16.5Z" fill="currentColor" stroke="none" />
        </>
      )}
      {proof === 'fading' && (
        <>
          {ring}
          <path d="M12 7.5V12l3 2" />
        </>
      )}
      {proof === 'proven' && (
        <>
          <circle cx="12" cy="12" r="9" fill="currentColor" stroke="none" />
          <path d="m8.25 12.25 2.5 2.5 5-5.25" stroke="var(--sc)" strokeWidth="2" />
        </>
      )}
    </svg>
  )
}

export default function SkillCard({ skill, big, proof, note }: { skill: Skill; big?: boolean; proof?: Proof; note?: string }) {
  const shown = proof ?? skill.proof
  const mvp = useMvp()
  useTrack(evidence)
  const recent = mvp && big ? evidenceFor(skill.id).slice(0, 3) : []
  if (mvp)
    return (
      <div className={cx('sc', 'mv-sc', shown, skill.weight, { big })}>
        <span className="sc-art">
          <Dim name={skill.art} size={96} />
        </span>
        <span className="sc-foot">
          <b>{skill.t}</b>
          <small className="mv-sc-state">
            <ProofGlyph proof={shown} />
            {note ?? PROOF_WORD[shown]}
          </small>
        </span>
        {big && (
          <span className="sc-more">
            {recent.length ? (
              <span className="mv-sc-evs" aria-label="Evidence, newest first">
                {recent.map((e, i) => (
                  <span key={i}>
                    {e.what} <em>{e.strength}</em>
                  </span>
                ))}
              </span>
            ) : (
              <span className="mv-sc-ev">{skill.ev}</span>
            )}
            <span className="mv-sc-meta">
              <span>{WEIGHT_WORD[skill.weight]}</span>
              <span>
                <Icon name="bolt" bold size={12} /> {earns(skill)} a check
              </span>
            </span>
            {skill.courses.length > 0 && (
              <span className="sc-courses" aria-label="Taught in">
                {skill.courses.map((c) => (
                  <i key={c.code + c.t} title={c.t}>
                    {c.code}
                  </i>
                ))}
              </span>
            )}
            <a href="#board" className="pill small dark sc-go">
              {shown === 'fading' ? 'Review it' : shown === 'new' ? 'Start it' : shown === 'proven' ? 'Keep it fresh' : 'Practise it'}
            </a>
          </span>
        )}
      </div>
    )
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
